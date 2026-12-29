"""Only connect public tables on the event organizer's approved HTTPS origin."""
from datetime import date, timedelta
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from host_scores import PublicPage, games

ROOT=Path(__file__).parent
LINKS=json.loads((ROOT/'score_sources.json').read_text())
EVENTS=json.loads((ROOT/'island.json').read_text())
INVENTORY=Path('discovered/connected.json')
AGENT='RinkRank/1.0 (+https://rinkrank.net/)'

class FixedOrigin(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def approved(key,url):
    if key not in EVENTS or key not in LINKS or not isinstance(url,str):return False
    try:
        parsed=urlsplit(url)
        return (parsed.scheme=='https' and parsed.netloc==urlsplit(LINKS[key]).netloc
            and not parsed.query and not parsed.fragment and '..' not in url
            and re.fullmatch(r'/[a-zA-Z0-9/_.~-]{0,220}',parsed.path) is not None
            and not re.search(r'login|private|roster|player|register|signup|scoreclock|contact|account|admin|logout',url,re.I))
    except ValueError:
        return False

def extract(key,url,html):
    if not approved(key,url):return {}
    parser=PublicPage()
    parser.feed(html)
    event=EVENTS[key]
    # Match against every division at the same organizer, not simply the first candidate.
    peers={k:EVENTS[k] for k,u in LINKS.items() if k in EVENTS and urlsplit(u).netloc==urlsplit(url).netloc}
    heading=' '.join(parser.headings).lower()
    terms=set(re.findall('[a-z]{4,}',event[1].split('·')[-1].lower()))-{'tournament','hockey','competition','annual','minor','classic','invitational','jamboree','house','female','tier','division'}
    if not terms.intersection(re.findall('[a-z]+',heading)):return {}
    rows={}
    for table in parser.tables:
        if not table:continue
        for k,gid,row in games(table,peers,allow_schedule=True,require_age=True):
            if k!=key:continue
            if gid in rows and rows[gid]!=row:return {}
            rows[gid]=row
    if len(rows)<2 or len(rows)>500:return {}
    if not any(re.search(r'\b(?:tournament|jamboree|classic|showdown|cup|invitational)\b',w,re.I) for w in [url.replace('-',' '),*parser.headings]):return {}
    return rows

def read(url):
    opener=build_opener(FixedOrigin)
    def fetch(target):
        return opener.open(Request(target,headers={'User-Agent':AGENT}),timeout=6)
    rules=RobotFileParser()
    try:
        with fetch('https://'+urlsplit(url).netloc+'/robots.txt') as f:
            rules.parse(f.read(500000).decode(errors='ignore').splitlines())
        if not rules.can_fetch(AGENT,url):raise PermissionError()
    except HTTPError as exc:
        if exc.code!=404:raise
    with fetch(url) as f:
        if f.headers.get_content_type()!='text/html':return ''
        return f.read(2500000).decode('utf-8','replace')

def inventory(day):
    if not INVENTORY.exists():return {}
    data=json.loads(INVENTORY.read_text())
    if not 0 <= (date.fromisoformat(day)-date.fromisoformat(data['date'])).days <= 2:return {}
    return {k:u for k,u in data['sources'].items() if approved(k,u) and EVENTS[k][3]>=day}

def merge(results,key,url,rows,day,now):
    if not rows:return 0
    eligible={gid:r for gid,r in rows.items() if r['score'] is None or r['date']<=day}
    if not eligible:return 0
    old=results.get(key,{})
    # Avoid mixing two providers or accepting a reused ID for a different matchup.
    if old and not old.keys() & eligible.keys():return 0
    for gid in old.keys() & eligible.keys():
        if any(old[gid][f]!=eligible[gid][f] for f in ['away','home']):return 0
    for gid,r in eligible.items():
        if old.get(gid,{}).get('score') is not None and r['score'] is None:continue
        old[gid]=r
    results[key]=old
    results.setdefault('_scoreChecks',{})[key]=now
    results.setdefault('_hostLinks',{})[key]=url
    return len(eligible)

def refresh(results,day):
    start=time.time()
    blocked=results.setdefault('_organizerBlocked',{})
    feeds=inventory(day)
    for key,url in sorted(feeds.items(),key=lambda x:EVENTS[x[0]][2]):
        if time.time()-start>90:break
        if url in blocked:continue
        if EVENTS[key][2]>day and start-results.get('_scoreChecks',{}).get(key,0)<21600:continue
        try:
            count=merge(results,key,url,extract(key,url,read(url)),day,int(time.time()))
            print('Organizer draw',key,count,'verified rows')
        except (HTTPError,PermissionError) as exc:
            if getattr(exc,'code',403) in (401,403,429):blocked[url]=day
            print('Organizer unavailable',key)
        except Exception as exc:
            print('Organizer check failed',key,type(exc).__name__)
