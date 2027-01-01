"""Build an province-wide BC tournament directory after the league site."""
import json,re,datetime as dt
from pathlib import Path
from html import escape as esc
from urllib.parse import quote
from collections import defaultdict,Counter
from zoneinfo import ZoneInfo
import tournament_crests as tc
from share import short
import tournament_pages as tp
from upcoming import digest

# Public PCAHA schedule IDs, divisions, labels and inclusive dates, Dec 27 directory.
events = {
 "201219": [
  "U9",
  "WEST COAST FALL CLASSIC",
  "2026-10-10",
  "2026-10-11"
 ],
 "202681": [
  "U21",
  "U21 BRAD BECKETT MEMORIAL TOURNAMENT",
  "2026-11-12",
  "2026-11-15"
 ],
 "202716": [
  "U13",
  "HOPE WILDCATS U13 TOURNAMENT",
  "2026-11-20",
  "2026-11-22"
 ],
 "203009": [
  "U13",
  "ICE BREAKER \"C\" TOURNAMENT - U13",
  "2026-11-13",
  "2026-11-15"
 ],
 "203158": [
  "U13",
  "U13 JAMBOREE",
  "2026-11-27",
  "2026-11-29"
 ],
 "203173": [
  "U18",
  "JIM FRYER MEMORIAL SCHOLARSHIP TOURNAMENT",
  "2027-01-30",
  "2027-01-30"
 ],
 "203307": [
  "U9",
  "SUPERHEARTS",
  "2026-11-27",
  "2026-11-29"
 ],
 "203423": [
  "U9",
  "BRIAN BRITTON MEMORIAL U9 TOURNAMENT",
  "2026-12-04",
  "2026-12-06"
 ],
 "203450": [
  "U13",
  "GIRLS WITH GOALS - U13C - POOL A",
  "2026-11-27",
  "2026-11-29"
 ],
 "203460": [
  "U13",
  "GIRLS WITH GOALS - U13C - POOL B",
  "2026-11-27",
  "2026-11-29"
 ],
 "203626": [
  "U18",
  "FRASER VALLEY U18 C SCHOLARSHIP TOURNAMENT",
  "2027-01-04",
  "2027-01-10"
 ],
 "203665": [
  "U9",
  "Candy Cane Tournament - U9",
  "2026-12-19",
  "2026-12-22"
 ],
 "203666": [
  "U7",
  "Candy Cane Tournament - U7",
  "2026-12-19",
  "2026-12-22"
 ],
 "203667": [
  "U13",
  "Winter Classic - U13",
  "2026-12-27",
  "2026-12-30"
 ],
 "203668": [
  "U15",
  "Winter Classic - U15",
  "2026-12-27",
  "2026-12-30"
 ],
 "203735": [
  "U13",
  "ABBOTSFORD U13 REP TOURNAMENT",
  "2026-12-04",
  "2026-12-06"
 ],
 "203835": [
  "U17",
  "PAT QUINN CLASSIC - U17 FLIGHT ONE",
  "2026-12-28",
  "2026-12-31"
 ],
 "203836": [
  "U17",
  "PAT QUINN CLASSIC - U17 FLIGHT TWO",
  "2026-12-28",
  "2026-12-31"
 ],
 "203837": [
  "U15",
  "PAT QUINN CLASSIC - U15",
  "2026-12-28",
  "2026-12-31"
 ],
 "203838": [
  "U13",
  "PAT QUINN CLASSIC - U13 FLIGHT ONE",
  "2026-12-27",
  "2026-12-30"
 ],
 "203839": [
  "U13",
  "PAT QUINN CLASSIC - U13 FLIGHT TWO",
  "2026-12-27",
  "2026-12-30"
 ],
 "203840": [
  "U13",
  "PAT QUINN CLASSIC - U13 FEMALE",
  "2026-12-27",
  "2026-12-30"
 ],
 "203841": [
  "U11",
  "PAT QUINN CLASSIC - U11 FEMALE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204157": [
  "U13",
  "2026 HERB HOUSE U13A MEMORIAL TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204158": [
  "U18",
  "2026 HERB HOUSE U18 C MEMORIAL TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204164": [
  "U18",
  "U18 REP MOUNTAIN MAYHEM - TIER 1",
  "2026-12-27",
  "2026-12-30"
 ],
 "204165": [
  "U18",
  "U18 REP MOUNTAIN MAYHEM - TIER 2",
  "2026-12-27",
  "2026-12-30"
 ],
 "204166": [
  "U18",
  "U18 REP MOUNTAIN MAYHEM - TIER 3",
  "2026-12-27",
  "2026-12-30"
 ],
 "204167": [
  "U18",
  "U18 REP MOUNTAIN MAYHEM - TIER 4",
  "2026-12-27",
  "2026-12-30"
 ],
 "204265": [
  "U9",
  "CANDY CANE TOURNAMENT - U9",
  "2026-12-19",
  "2026-12-22"
 ],
 "204280": [
  "U7",
  "CANDY CANE TOURNAMENT - U7",
  "2026-12-19",
  "2026-12-22"
 ],
 "204281": [
  "U11",
  "TRI CITIES FEMALE REP CLASSIC - U11 A",
  "2027-01-01",
  "2027-01-03"
 ],
 "204282": [
  "U13",
  "TRI CITIES FEMALE REP CLASSIC - U13 A",
  "2027-01-01",
  "2027-01-03"
 ],
 "204283": [
  "U15",
  "TRI CITIES FEMALE REP CLASSIC - U15 A",
  "2027-01-01",
  "2027-01-03"
 ],
 "204285": [
  "U18",
  "TRI CITIES FEMALE REP CLASSIC - U18 A",
  "2027-01-01",
  "2027-01-03"
 ],
 "204287": [
  "U7",
  "WINTER BREAK TOURNAMENT - U7",
  "2026-12-27",
  "2026-12-30"
 ],
 "204289": [
  "U9",
  "WINTER BREAK TOURNAMENT - U9 MAJOR",
  "2026-12-27",
  "2026-12-30"
 ],
 "204290": [
  "U9",
  "WINTER BREAK TOURNAMENT - U9 MINOR",
  "2026-12-27",
  "2026-12-30"
 ],
 "204324": [
  "U11",
  "U11A ALL-STAR CELEBRATION",
  "2026-12-21",
  "2026-12-22"
 ],
 "204342": [
  "U11",
  "WINTER CLASSIC",
  "2026-12-27",
  "2026-12-29"
 ],
 "204343": [
  "U9",
  "NORTH DELTA U9 WINTER CLASSIC - MINOR",
  "2026-12-19",
  "2026-12-21"
 ],
 "204346": [
  "U9",
  "NORTH DELTA U9 WINTER CLASSIC - MAJOR",
  "2026-12-19",
  "2026-12-21"
 ],
 "204368": [
  "U13",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U13 AAA",
  "2026-12-27",
  "2026-12-30"
 ],
 "204423": [
  "U15",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U15 - TIER 1",
  "2026-12-27",
  "2026-12-30"
 ],
 "204424": [
  "U15",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U15 - TIER 2",
  "2026-12-27",
  "2026-12-30"
 ],
 "204429": [
  "U15",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U15 - TIER 3",
  "2026-12-27",
  "2026-12-30"
 ],
 "204431": [
  "U18",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U18 - TIER 1",
  "2026-12-27",
  "2026-12-30"
 ],
 "204437": [
  "U18",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U18 - TIER 2",
  "2026-12-27",
  "2026-12-30"
 ],
 "204441": [
  "U18",
  "RICHMOND INTERNATIONAL ICE HOCKEY TOURNAMENT - U18 - TIER 3",
  "2026-12-27",
  "2026-12-30"
 ],
 "204443": [
  "U7",
  "FEMALE HOLIDAY CLASSIC - U7",
  "2026-12-19",
  "2026-12-21"
 ],
 "204444": [
  "U9",
  "FEMALE HOLIDAY CLASSIC - U9 - FULL ICE",
  "2026-12-19",
  "2026-12-21"
 ],
 "204445": [
  "U9",
  "FEMALE HOLIDAY CLASSIC - U9 - HALF ICE",
  "2026-12-19",
  "2026-12-21"
 ],
 "204457": [
  "U13",
  "PIRATES CUP TOURNAMENT - U13 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204458": [
  "U15",
  "PIRATES CUP TOURNAMENT - U15 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204460": [
  "U18",
  "PIRATES CUP TOURNAMENT - U18 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204462": [
  "U15",
  "ICE CRUSHER TOURNAMENT - U15 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204471": [
  "U11",
  "ABBOTSFORD U11 REP TOURNAMENT",
  "2026-12-18",
  "2026-12-20"
 ],
 "204473": [
  "U13",
  "WINTER CLASSIC - U13 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204477": [
  "U15",
  "WINTER CLASSIC - U15 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204479": [
  "U7",
  "ABBOTSFORD U7 MAJOR/MINOR TOURNAMENT",
  "2026-12-21",
  "2026-12-23"
 ],
 "204480": [
  "U9",
  "ABBOTSFORD U9 MAJOR TOURNAMENT",
  "2026-12-21",
  "2026-12-23"
 ],
 "204485": [
  "U13",
  "U13A ALL STAR CELEBRATION",
  "2026-12-22",
  "2026-12-23"
 ],
 "204499": [
  "U11",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204503": [
  "U7",
  "TNT TOURNAMENT - U7 C",
  "2026-12-18",
  "2026-12-22"
 ],
 "204507": [
  "U9",
  "TNT TOURNAMENT - U9 C",
  "2026-12-18",
  "2026-12-22"
 ],
 "204517": [
  "U21",
  "MISTLETOE CLASSIC - U21",
  "2026-12-27",
  "2026-12-30"
 ],
 "204519": [
  "U13",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204521": [
  "U15",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE CHARITY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204537": [
  "U7",
  "ANGELS ON ICE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204542": [
  "U9",
  "ANGELS ON ICE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204548": [
  "U11",
  "ANGELS ON ICE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204554": [
  "U13",
  "ANGELS ON ICE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204555": [
  "U15",
  "ANGELS ON ICE",
  "2026-12-27",
  "2026-12-30"
 ],
 "204557": [
  "U11",
  "ABBOTSFORD U11 REC TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204559": [
  "U13",
  "ABBOTSFORD U13 REC TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204560": [
  "U11",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204561": [
  "U13",
  "ICE CRUSHER TOURNAMENT - U13 C",
  "2026-12-27",
  "2026-12-30"
 ],
 "204564": [
  "U15",
  "U15A ALL STAR CELEBRATION",
  "2027-01-02",
  "2027-01-03"
 ],
 "204576": [
  "U13",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204577": [
  "U15",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204578": [
  "U18",
  "VANCOUVER MINOR 19TH ANNUAL CANUCK PLACE HOCKEY TOURNAMENT",
  "2026-12-27",
  "2026-12-30"
 ],
 "204580": [
  "U11",
  "WINTER CLASSIC - POOL A",
  "2026-12-27",
  "2026-12-29"
 ],
 "204584": [
  "U11",
  "WINTER CLASSIC - POOL B",
  "2026-12-27",
  "2026-12-29"
 ],
 "204589": [
  "U18",
  "U18 \"C' FROZEN FACEOFF",
  "2026-12-27",
  "2026-12-29"
 ],
 "204590": [
  "U13",
  "WINTER ROUND UP",
  "2026-12-27",
  "2026-12-30"
 ],
 "204591": [
  "U11",
  "WINTER ROUND UP",
  "2026-12-27",
  "2026-12-30"
 ],
 "204592": [
  "U7",
  "WINTER ROUND UP",
  "2026-12-27",
  "2026-12-30"
 ],
 "204594": [
  "U13",
  "FOR THE LOVE OF THE GAME Tournament",
  "2026-12-30",
  "2026-12-31"
 ],
 "204635": [
  "U9",
  "WINTER ROUND UP",
  "2026-12-27",
  "2026-12-30"
 ],
 "204667": [
  "U9",
  "MISTLETOE CLASSIC - U9",
  "2026-12-27",
  "2026-12-30"
 ],
 "204668": [
  "U7",
  "MISTLETOE CLASSIC - U7",
  "2026-12-27",
  "2026-12-30"
 ],
 "204700": [
  "U11",
  "NORTH DELTA U11A WINTER CLASSIC - GROUP 1",
  "2027-01-01",
  "2027-01-03"
 ],
 "204701": [
  "U11",
  "NORTH DELTA U11A WINTER CLASSIC - GROUP 2",
  "2027-01-01",
  "2027-01-03"
 ],
 "204703": [
  "U13",
  "HOLIDAY BASH \"C\" TOURNAMENT - U13 C",
  "2027-01-01",
  "2027-01-03"
 ],
 "204704": [
  "U18",
  "HOLIDAY BASH \"C\" TOURNAMENT - U18 C",
  "2027-01-01",
  "2027-01-03"
 ]
}
from bc_directory import FILE,SOURCES,NC_ENABLED
directory=json.loads(FILE.read_text())
island=json.loads(FILE.with_name('island.json').read_text())
for key,entry in directory.items():
    if not key.startswith('nc-'):
        events[key]=[events.get(key,entry)[0], *entry[1:4]]
root=Path('public')
club_paths=tc.export(root)
zone=ZoneInfo('America/Vancouver')
today=dt.datetime.now(zone).date().isoformat()
cal=json.loads(Path('scores/PCAHA-schedule.json').read_text())
feed=json.loads(Path('scores/PCAHA-all.json').read_text())
lookup=cal.get('tournaments',{})
games=defaultdict(dict)
teams={}
candidates=defaultdict(list)
def norm(s):return re.sub('[^A-Z0-9]','',re.sub(r' \(\d+\) (?=U\d)', '',s.upper()))
for div in ['u11','u13','u15','u17','u18']:
    data=json.loads((root/'data'/(div+'.json')).read_text())
    for t in data['teams'].values():
        t['average']=data.get('avgGoals')
        candidates[norm(t['n'])].append(t)
        if t.get('publicPath'):teams[norm(t['n'])]=t
for gid,r in lookup.items():
    sid=r['id']
    if not re.fullmatch(r'\d+',sid) or sid in ('199265','199394'):continue
    if sid not in events:events[sid]=[r['age'],r['name'],r['date'],r['date']]
    e=events[sid];e[2]=min(e[2],r['date']);e[3]=max(e[3],r['date'])
    games[sid][gid]=dict(r,score=None)
for r in feed:
    gid=r['game_id']
    if r['season']!='2026-27' or not re.fullmatch(r'U\d+(?:T|PQ)\d+',gid) or not r['status'].startswith('FINAL'):continue
    if gid in lookup:sid=lookup[gid]['id']
    else:
        match=[k for k,(age,n,a,b) in events.items() if gid.startswith(age+'T') and norm(n)==norm(r['schedule']) and a<=r['date']<=b]
        if len(match)!=1:continue
        sid=match[0]
    if sid not in events:continue
    games[sid][gid]=dict(date=r['date'],away=r['away_team'],home=r['home_team'],time=r['status'],arena='',score=[r['away_score'],r['home_score']])
css='''*{box-sizing:border-box}body{margin:0;background:#f1f5fb;color:#10244b;font:16px/1.5 system-ui}main{max-width:1080px;margin:auto;padding:20px}a{color:#1554ba;text-decoration:none;font-weight:750}a:hover{text-decoration:underline}header{margin:18px 0;padding:clamp(20px,4vw,42px);background:linear-gradient(115deg,#09234b,#155cb8);color:white;border-radius:22px}h1{font-size:clamp(26px,5vw,42px);line-height:1.14;margin:12px 0}h2{font-size:22px;margin:26px 0 12px}header a{color:white;text-decoration:underline}small,.tag{font-size:13px;font-weight:700}small{color:#506686}.tag{letter-spacing:1px;color:#a2f1e1}input,select,.button{max-width:100%;border:1px solid #cfdbeb;background:white;border-radius:12px;padding:12px;font:inherit;color:#143568}input{flex:1;min-width:150px}.button{display:inline-block;background:#087457;color:white;font-weight:700;border:none}nav,.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.row{justify-content:space-between}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px}article{background:white;border:1px solid #d6e1f1;border-radius:16px;padding:17px;overflow-wrap:anywhere}h3{line-height:1.3;margin:10px 0}article p{margin:7px 0;color:#486085;font-size:14px}b{font-size:20px}img{vertical-align:middle}footer{margin:28px 0;color:#526888;font-size:14px}summary{cursor:pointer;font-weight:bold}section[hidden],article[hidden]{display:none}'''

LIVE='''<script>
(async()=>{
const el=(tag,text,cls)=>{const x=document.createElement(tag);x.textContent=text;if(cls)x.className=cls;return x};
const area=document.querySelector('#daily'),id=area?location.pathname.split('/')[2]:'';
const day=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Vancouver',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const readScores=async url=>{
 const response=await fetch(url+'?period='+Math.floor(Date.now()/300000),{credentials:'omit',referrerPolicy:'no-referrer',cache:'no-cache',signal:AbortSignal.timeout(15000)});
 if(!response.ok)throw Error('Score feed unavailable');
 const data=await response.json();
 if(!Number.isFinite(data._checkedAt))throw Error('Missing check time');
 return data;
};
let pack=await readScores('/tournament-results.json').catch(()=>null);
if(!pack||Date.now()-pack._checkedAt*1000>1800000){
 const fresh=await readScores('https://raw.githubusercontent.com/cronneseth/pcaha-analytics/tournament-results/results.json').catch(()=>null);
 if(fresh&&(!pack||fresh._checkedAt>pack._checkedAt))pack=fresh;
}
if(!pack){if(area)area.append(el('small','Live updates unavailable. Check the official schedule.'));pack={}}
if(area){
 const refreshAt=Date.now()+1800000;
 const refreshWhenVisible=()=>{
  if(document.visibilityState==='visible'&&Date.now()>=refreshAt&&!document.querySelector('input:focus,textarea:focus,select:focus,[contenteditable=true]:focus'))location.reload();
 };
 setInterval(refreshWhenVisible,30000);
 document.addEventListener('visibilitychange',refreshWhenVisible);
}
const checkedText=sid=>{const ts=pack._scoreChecks?.[sid];return ts?'Checked '+new Date(ts*1000).toLocaleString('en-CA',{timeZone:'America/Vancouver',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' Pacific':''};
if(!id){for(const card of document.querySelectorAll('article[data-age]')){
 const link=card.querySelector('h3 a'),sid=card.dataset.sid;
 const games=Object.values(pack[sid]||{});
 const badge=card.querySelector('.coverage');
 const host=pack._hostLinks?.[sid];
 if(host&&host.startsWith('https://')&&!games.length){
   const a=el('a','Organizer results ↗');a.href=host;card.append(el('br',''),a);
   card.dataset.coverage='external';badge.textContent='Organizer results';
 }
 if(!games.length)continue;
 if(games.some(g=>!g.score&&g.date>=day&&!/TBD|TBA/i.test(g.home+g.away))){
    const more=el('a','Tournament preview →');more.href='/tournaments/'+sid+'/'
    const existing=card.querySelector('a[href="/tournaments/'+sid+'/"]:not(h3 a)')
    if(existing)existing.textContent=more.textContent
    else card.append(el('br',''),more)
 }
 const finals=games.filter(g=>g.score);
 if(finals.length){card.dataset.coverage='results';badge.textContent='Scores available'}
 else if(card.dataset.coverage!=='results'){card.dataset.coverage='schedule';badge.textContent='Schedule available'}
 if(card.dataset.host==='yes'&&finals.length){
   const d=el('details','');d.append(el('summary','View finals'));
   for(const g of finals.sort((a,b)=>b.date.localeCompare(a.date)))d.append(el('p',g.date+' · '+g.away+' '+g.score[0]+' – '+g.score[1]+' '+g.home));
   card.append(d)
 }
 if(checkedText(sid))card.append(el('div',checkedText(sid),'checktime'));
 card.dataset.search+=' '+games.map(g=>g.home+' '+g.away).join(' ');
 card.querySelector('p').textContent=games.filter(g=>g.score).length+' finals / '+games.length+' games';
 const latest=games.filter(g=>g.date===day);
 if(latest.length){card.querySelector('p').textContent='Today · '+latest.filter(g=>g.score).length+' finals / '+latest.length+' games';card.dataset.search+=' '+latest.map(g=>g.home+' '+g.away).join(' ')}
}filter();return}
if(checkedText(id))area.append(el('small',checkedText(id)));
const all=JSON.parse(document.querySelector('#baseline').textContent), extra=pack[id]||{};
for(const [key,g] of Object.entries(extra))if(!all[key]||g.score||!all[key].score)all[key]=g;
const played=Object.entries(all);if(!played.length&&!pack._tables?.[id])return;
const stats=new Map();
for(const [gid,g] of played){
 if(!g.score)continue;
 [g.away,g.home].forEach((name,i)=>{let s=stats.get(name)||[0,0,0,0,0,0];const f=g.score[i],a=g.score[1-i];s[0]++;s[f>a?1:f<a?2:3]++;s[4]+=f;s[5]+=a;stats.set(name,s)})
}
const official=pack._tables?.[id];
if(official?.groups?.length){
 const old=document.querySelector('main > details');if(old)old.hidden=true;
 area.append(el('h2','Official standings'),el('small','Official order · Checked '+new Date(official.checked*1000).toLocaleString('en-CA',{timeZone:'America/Vancouver',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' Pacific · Scroll for all columns'));
 for(const group of official.groups){const wrap=el('div','');wrap.style.overflowX='auto';const table=el('table','');table.style.cssText='width:100%;text-align:center;background:white;border-spacing:0;font-size:14px;margin:12px 0';
 group.forEach((values,i)=>{const row=el('tr','');values.forEach((v,j)=>{const cell=el(i?'td':'th',v);cell.style.cssText='padding:9px;border-bottom:1px solid #d6e1f1;'+(j===1?'min-width:175px;text-align:left;':'')+(group[0][j]==='PTS'?'font-weight:800;color:#084fb2;background:#e8f2ff':'');row.append(cell)});table.append(row)});wrap.append(table);area.append(wrap)}
 if(official.groups.some(g=>g[0].includes('SP')))area.append(el('small','SP = sportsmanship points. Points and order follow the organizer.'))
}else if(stats.size){const old=document.querySelector('main > details');if(old)old.hidden=true;
 area.append(el('h2','Tournament standings'),el('small','Unofficial · Reported finals only. Sorted by wins, then team name. Pools, points and tiebreakers may differ.'));
 const wrap=el('div','');wrap.style.overflowX='auto';const table=el('table','');table.style.cssText='width:100%;text-align:left;background:white;border-spacing:8px;font-size:14px';
 const row=(list,tag)=>{const tr=el('tr','');list.forEach(v=>tr.append(el(tag,v)));table.append(tr)};
 row(['Team','GP','W','L','T','GF','GA'],'th');for(const [name,v] of [...stats].sort((a,b)=>b[1][1]-a[1][1]||a[0].localeCompare(b[0])))row([name,...v],'td');wrap.append(table);area.append(wrap)
}
const drawn=new Set();
const host=pack._host?.[id];
if(host?.draw?.length){
 const box=el('section','');area.append(box);
 box.append(el('h2',(id==='204580'?'Rocky Point':'Belcarra')+' · Medal round'),el('small','Port Moody · Dec 29 · Checked '+new Date(host.checked*1000).toLocaleString('en-CA',{timeZone:'America/Vancouver',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' Pacific'));
 const grid=el('div','','grid');box.append(grid);
 for(const r of host.draw){const mapped=({204580:[1228,1229,1230,1231],204584:[1241,1242,1244,1245]})[id]?.[['SF1','SF2','Gold','Bronze'].indexOf(r[7])];if(mapped&&all['U11T'+mapped])continue;const c=el('article','');grid.append(c);c.append(el('small',r[7].replace('SF','Semifinal ')+' · '+r[2]+' · Rink '+r[4]),el('h3',r[5]+' vs '+r[6]))}
 const d=el('details','');d.append(el('summary','Organizer round robin standings & results'));
 const wrap=el('div','');wrap.style.overflowX='auto';const t=el('table','');t.style.cssText='width:100%;background:white;border-spacing:10px;text-align:left';
 host.table.forEach((vals,i)=>{const tr=el('tr','');vals.slice(0,8).forEach(x=>tr.append(el(i?'td':'th',x)));t.append(tr)});wrap.append(t);d.append(wrap);
 for(const r of host.scores)d.append(el('p',r[1]+' · '+r[5]+' vs '+r[6]));box.append(d);
}
if(id==='204473'||id==='204477'){
 const age=id==='204473'?'U13':'U15';
 const panel=el('section','');panel.append(el('h2','Winter Classic · Dec 30'));
 const src=el('a','Coquitlam’s published draw ↗');src.href='https://coquitlamminorhockey.org/wp-content/uploads/sites/29/2026/12/TOURNAMENT-WORKBOOK_26-27_WINTER-CLASSIC-U13C-Schedule.pdf'.replace('U13C',age+'C');panel.append(src);
 area.append(panel)
}
drawPlayoffs(area,id,all,drawn,el)
const missing=new Map();
for(const [gid,g] of Object.entries(extra).sort((a,b)=>a[1].date.localeCompare(b[1].date))){
 if(drawn.has(gid))continue;
 const card=document.getElementById('game-'+gid);
 if(card){if(g.date<day&&!g.score)continue;
 if((g.away==='TBD'||g.home==='TBD')&&!g.score)continue;
 const labels=card.querySelectorAll('.row p');if(card.dataset.away!==g.away||card.dataset.home!==g.home){labels[0].textContent=g.away;labels[1].textContent=g.home;}
 if(g.score){card.querySelector('small').textContent=g.time+' · '+gid;card.querySelectorAll('b').forEach((b,i)=>b.textContent=g.score[i]);}continue}
 if(host && g.date==='2026-12-29' && g.home==='TBD' && g.away==='TBD')continue;
 if(!missing.has(g.date))missing.set(g.date,[]);missing.get(g.date).push([gid,g]);
}
for(const grid of document.querySelectorAll('main > .grid')){if(grid.children.length&&grid.querySelectorAll('article:not([hidden])').length===0){grid.hidden=true;if(grid.previousElementSibling?.tagName==='H2')grid.previousElementSibling.hidden=true}}
if(missing.size){document.querySelector('#unlisted')?.remove();for(const date of [...missing.keys()].sort()){
 const grid=el('div','','grid');const pending=missing.get(date).some(([,g])=>g.away==='TBD'||g.home==='TBD');area.append(el('h2',date+(pending?' · Matchups pending':' · Games')),grid);
 for(const [gid,g] of missing.get(date)){const c=el('article','');c.id='game-'+gid;grid.append(c);c.append(el('small',(!g.score&&g.time.startsWith('FINAL')?'Score pending':g.time)+' · '+gid));[g.away,g.home].forEach((team,i)=>{const r=el('div','','row');r.append(el('p',team),el('b',g.score?g.score[i]:''));c.append(r)});c.append(el('small',g.arena))}
}}
projections(all).catch(()=>previewSection(all,[],day+' 00:00'));
})().catch(()=>{const x=document.querySelector('#daily');if(x)x.textContent='In-day feed unavailable. Check the official schedule for the latest results.'});
</script>'''

hosts={"203838":"https://patquinnclassic.com/scores-standings/","203839":"https://patquinnclassic.com/scores-standings/","203840":"https://patquinnclassic.com/scores-standings/","203841":"https://patquinnclassic.com/scores-standings/","204157":"https://www.nwmha.ca/U13A-tournament.cfm","204158":"https://www.nwmha.ca/U18C-tournament.cfm","204164":"https://chilliwackminorhockey.msa4.rampinteractive.com/content/home-tournaments","204165":"https://chilliwackminorhockey.msa4.rampinteractive.com/content/home-tournaments","204166":"https://chilliwackminorhockey.msa4.rampinteractive.com/content/home-tournaments","204167":"https://chilliwackminorhockey.msa4.rampinteractive.com/content/home-tournaments","204287":"https://www.surreyminorhockey.com/tournaments","204289":"https://www.surreyminorhockey.com/tournaments","204290":"https://www.surreyminorhockey.com/tournaments","204342":"https://nvmha.com/winter-classic/","204368":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204423":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204424":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204429":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204431":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204437":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204441":"https://richmondjetsmha.com/tournaments/ribmht/ribmht-home/","204457":"https://www.pocominorhockey.com/piratescup/","204458":"https://www.pocominorhockey.com/piratescup/","204460":"https://www.pocominorhockey.com/piratescup/","204462":"https://events.teamsnap.com/events/51575/results","204473":"https://coquitlamminorhockey.org/tournaments/schedule/","204477":"https://coquitlamminorhockey.org/tournaments/schedule/","204517":"https://www.aldergroveminorhockey.ca/tournaments","204537":"https://www.lgiha.com/angels-on-ice/","204542":"https://www.lgiha.com/angels-on-ice/","204548":"https://www.lgiha.com/angels-on-ice/","204554":"https://www.lgiha.com/angels-on-ice/","204555":"https://www.lgiha.com/angels-on-ice/","204557":"https://abbotsfordminorhockey.ca/u11-u13-rec-tournament/","204559":"https://abbotsfordminorhockey.ca/u11-u13-rec-tournament/","204561":"https://events.teamsnap.com/events/51575/results","204580":"https://tourneys.pmaha.com/u11/schedule-results/","204584":"https://tourneys.pmaha.com/u11/schedule-results/","204589":"https://www.langleyminorhockey.ca/u18tournament","204590":"https://ridgemeadowshockey.com/winter_round_up/","204591":"https://ridgemeadowshockey.com/winter_round_up/","204592":"https://ridgemeadowshockey.com/winter_round_up/","204635":"https://ridgemeadowshockey.com/winter_round_up/","204667":"https://www.aldergroveminorhockey.ca/tournaments","204668":"https://www.aldergroveminorhockey.ca/tournaments"}
css+='''[hidden]{display:none!important}.places{margin:12px 0}.places summary{cursor:pointer;color:#1454aa;font-weight:750}.save{border:none;background:#eaf2ff;color:#164a97;padding:9px 12px;border-radius:12px;font:700 14px system-ui;cursor:pointer}article .save{float:right;margin:0 0 6px 6px}.save[aria-pressed=true]{background:#ffedb1;color:#604301}.bracket{display:grid;grid-template-columns:1fr 1fr;gap:26px}.bracket article{margin:12px 0;border-top:4px solid #1c66c4}.bracket>div+div article{border-color:#d69b20}.bracket .row{padding:8px 0;border-bottom:1px solid #edf2fa}.winner{color:#087159;font-weight:800}.projection{font-size:13px;color:#133a71;font-weight:700;background:#eff5ff;padding:10px;border-radius:10px;margin-top:10px}.projection div{height:7px;border-radius:7px;margin:6px 0}@media(max-width:640px){.bracket{grid-template-columns:1fr;gap:0}}'''
css+='''.watch{margin:18px 0;padding:clamp(15px,3vw,26px);border:1px solid #cadcf3;border-radius:18px;background:linear-gradient(125deg,#e2eeff,#e1f6f2)}.watch h2{margin:5px 0 8px;line-height:1.2}.watch p{margin:7px 0 14px}.watch small{color:#076758;letter-spacing:.04em}.watch .pick{display:block;background:white;padding:17px;border-radius:14px;box-shadow:0 3px 10px #1537640a;overflow-wrap:anywhere}.pick h3{color:#0d2851}.pick p{font-size:14px;font-weight:500;color:#334965}.pick strong{font-size:14px}.pick:hover{outline:2px solid #236ac4;text-decoration:none}.watch .grid+h2{margin-top:19px}article:target{outline:3px solid #3480dc;scroll-margin:20px}'''
urls=[]
def page(path,title,content,description,region=None):
    dest=root/path.strip('/');dest.mkdir(parents=True,exist_ok=True)
    url='https://rinkrank.net'+path;urls.append(url)
    doc=f'''<!doctype html><html lang="en-CA"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | RinkRank</title><link rel="canonical" href="{url}"><meta property="og:title" content="{esc(title)} | RinkRank">{tp.meta(path,title,description,region)}<style>{css}</style><main><nav><a href="/"><img width="36" src="/v2/rink.svg" alt=""> RinkRank</a> / <a href="/tournaments/">Tournaments</a></nav><nav id="saved" aria-label="Saved tournaments"></nav>{content}<footer>Pacific time · PCAHA score checks run every 30 minutes from 7:13 AM to 11:43 PM on tournament days. Selected organizers are checked on event days. External results open on the organizer’s site. Reload for updates. Coverage can be partial. Check the official schedule for changes. Tournament games are excluded from league records and rankings.</footer></main></html>'''
    doc=doc.replace(LIVE,'<script src="/tournament-tools.js"></script>'+LIVE)
    (dest/'index.html').write_text(doc)
def nice(d):return dt.date.fromisoformat(d).strftime('%b %-d')
def label(n):return re.sub(r'\bU(\d+)([ac]?)\b',lambda m:m[0].upper(),n.title())
def display(n):
    t=teams.get(norm(n));return tc.mark(club_paths,n,t,28)+'<a href="'+esc(t['publicPath'])+'">'+esc(short(t))+'</a>' if t else tc.mark(club_paths,n,None,28)+esc(label(n))

from model import flatten_for,TIE_FACTOR
ratings={}
for key,items in candidates.items():
    if len(items)!=1:continue
    t=items[0]
    if (t.get('lgp') or 0)<5 or not all(t.get(k) for k in ('off','def','average','c','id')):continue
    ratings[key]={k:t[k] for k in ('off','def','average','c','id')}
    ratings[key]['power']=flatten_for(t['lgp'])
(root/'tournament-ratings.json').write_text(json.dumps(dict(ratings=ratings,tie=TIE_FACTOR)))
(root/'tournament-tools.js').write_text(Path(__file__).with_name('tournament-tools.js').read_text() + '\n' + Path(__file__).with_name('tournament-crests.js').read_text())

def records(rows):
    totals=defaultdict(Counter)
    for _,r in rows:
        if r['score'] is None:continue
        for i,k in enumerate(('away','home')):
            f,g=r['score'][i],r['score'][1-i];c=totals[r[k]]
            c['W' if f>g else 'L' if f<g else 'T']+=1;c['gf']+=f;c['ga']+=g
    if not totals:return ''
    html='<details><summary>Team records · reported finals only</summary><p>Alphabetical, not official pool standings. W–L–T and goals for–against.</p>'
    for team,c in sorted(totals.items()):
        html+=f'<div class="row"><p>{display(team)}</p><strong>{c["W"]}–{c["L"]}–{c["T"]} · {c["gf"]}–{c["ga"]}</strong></div>'
    return html+'</details>'

events.update({k:v[:4] for k,v in {**directory,**island}.items() if '-' in k})
regions={k:(island[k][5] if k.startswith('bc-') else 'Vancouver Island' if k in island else directory[k][4] if k in directory else 'Lower Mainland') for k in events}
# Public team-only schedules captured Dec 29. Prefer a newer scored record.
snapshots=json.loads(Path(__file__).with_name('january-fixtures.json').read_text())
for key,fixtures in snapshots.items():
    if key not in events:continue
    for gid,fixture in fixtures.items():
        if events[key][2]<=fixture['date']<=events[key][3]:
            games[key].setdefault(gid,fixture)
ages={a for v in events.values() for a in v[0].split('/') if a.startswith('U') and a[1:].isdigit()}
css+='.coverage{display:block;width:fit-content;margin:0 0 9px;border-radius:7px;padding:3px 8px;font-size:12px;font-weight:750;background:#edf1f8;color:#475b78}[data-coverage=results] .coverage{color:#066047;background:#d4f8ea}[data-coverage=schedule] .coverage{color:#1347a2;background:#e4edff}[data-coverage=external] .coverage{color:#644016;background:#fff1d9}.checktime{font-size:12px;color:#526888;margin-top:10px}'
coverage={'results':'Scores available','schedule':'Schedule available','waiting':'Awaiting schedule','external':'Organizer results','listing':'Official website only'}
def mark(card,sid,kind):
    return card.replace('<article ',f'<article data-sid="{esc(sid)}" data-start="{a}" data-end="{b}" data-coverage="{kind}" ',1).replace('<small>',f'<span class="coverage">{coverage[kind]}</span><small>',1)
groups=['Happening now','Coming up','Completed']
sections=[[],[],[]];attached=defaultdict(set)
def event_label(age,name,a,b):
    title=label(name) if name.isupper() else name
    title=re.sub(r'(\d)(Th|Rd|St|Nd)\b',lambda m:m[0].lower(),title)
    return title+(' · '+age if age.lower() not in title.lower() and age!='Open' else '')+' · '+tp.period(a,b)
by_age={a:set() for a in sorted(ages,key=lambda x:int(x[1:]))}
calendar={}
by_city=defaultdict(set)
# Public rink cities from tournament-results, for events missing in the base calendar.
rink_cities=json.loads(Path(__file__).with_name('tournament-cities.json').read_text())
title_counts=Counter(event_label(*v) for v in events.values())
for sid,(age,name,a,b) in events.items():
    idx=0 if a<=today<=b else 1 if a>today else 2
    page_title=event_label(age,name,a,b)
    title=label(name) if name.isupper() else name
    if title_counts[page_title]>1:
        title+=' · Schedule '+sid
        page_title+=' · Schedule '+sid
    n=esc(title);path='/tournaments/'+sid+'/'
    date=tp.period(a,b);official='https://games.pcaha.ca/schedules/'+sid
    region=regions[sid]
    if age=='Open':age='Division unlisted'
    months=' '.join(sorted({a[:7],b[:7]}))
    summary=f'{title} · {age} hockey in {region}, {date}. '
    levels=[x for x in age.split('/') if x in by_age]
    places=tp.locations('',games[sid].values()) or rink_cities.get(sid) or tp.locations(name,[])
    calendar[sid]=dict(name=title,age=age,start=a,end=b,place=places[0] if places else region,
                       scheduled=bool(games[sid]),baseline=digest([games[sid],island.get(sid),hosts.get(sid)]))
    for x in levels:by_age[x].add(sid)
    for x in places:by_city[x].add(sid)
    more='<nav>'+tp.directory_links('city',places)+tp.directory_links('age',levels)+'</nav>'+tp.related(sid,events,regions)
    if sid in island and sid not in snapshots:
        host_info={'vi-39a4484615c6':'https://www.lakecowichanminorhockey.com/content/tournaments',
                   'vi-07628170df12':'https://www.crmha.ca/content/tournaments',
                   'vi-212b0894c497':'https://www.jdfminorhockey.com/content/tournaments1'}
        official=esc(host_info.get(sid,island[sid][4]))
        source='BC Hockey directory' if 'www.bchockey.net/member-info/tournaments' in official else 'Host information' if sid.startswith('bc-') else 'Event information'
        descriptor='BC Hockey listing' if sid.startswith('bc-') else 'Event listing'
        card=f'<article data-month="{months}" data-region="{esc(region)}" data-age="{age}" data-search=""><small>{esc(region)} · {age} · {date}</small><h3><a href="{official}">{esc(name)}</a></h3><p>{descriptor} · Check with the host for scores</p><a href="{official}">{source} ↗</a></article>'
        card=card.replace('<h3><a href="'+official+'">','<h3><a href="'+path+'">').replace('<article ', '<article data-host="yes" ')
        guide=f'<header><div class="tag">{esc(region)} · {age}</div><h1>{esc(name)}</h1><p>{date}</p><a href="{official}">{source} ↗</a></header>'
        guide+=f'<nav><a href="{tp.regional(region)}">{esc(region)} tournaments</a><a href="/tournaments/">All BC tournaments</a></nav>'
        guide+='<div id="daily"></div><script type="application/json" id="baseline">{}</script>'
        note='Search BC Hockey for sanction '+sid[3:]+'. ' if source=='BC Hockey directory' else ''
        guide+=f'<article id="unlisted"><h2>Schedule and results</h2><p>{note}Check the <a href="{official}">{source.lower()}</a> for game times, rink assignments and results.</p></article>'
        page(path,page_title,guide+more+LIVE,summary+'Find tournament dates, official information and other events in the region.',region)
        sections[idx].append((a,n,mark(card,sid,"listing")))
        continue
    if sid.startswith('nc-'):official=SOURCES['nc']+'/'+sid[3:]
    if sid=='bc-3916':
        official='https://page.spordle.com/battle-of-the-biscuit/schedule-stats-standings/599ab4b2-6f05-48eb-99bd-9f6b80810e12?scheduleId=201462'
    rows=sorted(games[sid].items(),key=lambda pair:(pair[1]['date'],pair[0]))
    count=sum(r['score'] is not None for _,r in rows)
    names=sorted({r[k] for _,r in rows for k in ['away','home']})
    marks=''.join(dict.fromkeys(tc.mark(club_paths,x,teams.get(norm(x)),25) for x in names[:5]))
    info=f'{count} finals · {len(rows)-count} other listings' if rows else 'View official schedule ↗'
    if sid in snapshots:info=f'{len(rows)} scheduled games · Results via organizer'
    card=f'<article data-month="{months}" data-region="{esc(region)}" data-age="{age}" data-search="{esc(" ".join(names))}"><small>{esc(region)} · {age} · {date}</small><h3><a href="{path}">{n}</a></h3>{marks}<p><a href="{official}">{info}</a></p></article>' if not rows else f'<article data-month="{months}" data-region="{esc(region)}" data-age="{age}" data-search="{esc(" ".join(names))}"><small>{esc(region)} · {age} · {date}</small><h3><a href="{path}">{n}</a></h3>{marks}<p>{info}</p><a href="{path}">Games &amp; results →</a></article>'
    if sid.startswith('nc-') and not NC_ENABLED and not rows:
        card=f'<article data-month="{months}" data-region="{esc(region)}" data-age="{age}" data-search=""><small>{esc(region)} · {age} · {date}</small><h3><a href="{official}">{n}</a></h3><p>Scores hosted by HiSports</p><a href="{official}">Official schedule &amp; results ↗</a></article>'
        card=card.replace('<h3><a href="'+official+'">','<h3><a href="'+path+'">')
    elif not rows:
        card=card.replace('</article>',f'<a href="{path}">Games &amp; results →</a></article>')
    kind='external' if sid.startswith('nc-') and not NC_ENABLED and not rows else 'results' if count else 'schedule' if rows else 'waiting'
    sections[idx].append((a,n,mark(card,sid,kind)))
    share='https://api.whatsapp.com/send/?text='+quote(title+' · '+age+' · https://rinkrank.net'+path,safe='')
    detail=f'<header><div class="tag">{esc(region)} · {age} · {date}</div><h1>{n}</h1><a href="{official}">Official schedule ↗</a></header><nav><a class="button" href="{share}">Share on WhatsApp</a><a href="/tournaments/">All tournaments</a></nav>'
    if sid in snapshots:
        detail+=tp.official_board(official, sid.startswith('nc-'))
    detail+='<div id="daily"></div><script type="application/json" id="baseline">'+json.dumps(dict(rows)).replace('<',r'\u003c')+'</script>'
    if sid in hosts:
        detail+=f'<p><a href="{esc(hosts[sid])}">Tournament organizer ↗</a></p>'
    detail+=records(rows)
    if not rows:detail+=f'<p id="unlisted">Games for this schedule are not yet available on RinkRank. <a href="{official}">See official games and results ↗</a></p>'
    for day in sorted({r['date'] for _,r in rows}):
        detail+='<h2>'+nice(day)+'</h2><div class="grid">'
        for gid,r in rows:
            if r['date']!=day:continue
            score=r['score'];status=r['time']
            if not score and status.startswith('FINAL'):status='Final · score pending'
            detail+=f'<article id="game-{esc(gid)}" data-away="{esc(r["away"])}" data-home="{esc(r["home"])}"><small>{esc(status)} · {esc(gid)}</small>'
            for i,k in enumerate(['away','home']):
                team=r[k];t=teams.get(norm(team))
                if t and idx!=2:attached[t['publicPath']].add(f'<a href="{path}">{n} · {date}</a>')
                detail+=f'<div class="row"><p>{display(team)}</p><b>{score[i] if score else ""}</b></div>'
            detail+='<small>'+esc(r['arena'])+'</small></article>'
        detail+='</div>'
    # Forecasts use the same merged schedule as standings.
    detail=detail.replace('<nav><a class="button"',f'<nav><a href="{tp.regional(region)}">{esc(region)} tournaments</a><a class="button"')
    page(path,page_title,detail+more+LIVE,summary+'See the official game schedule, results and standings when available.',region)
coverage_options=''.join(f'<option value="{k}">{v}</option>' for k,v in coverage.items())
month_options=''.join(f'<option value="{m}">'+dt.date.fromisoformat(m+'-01').strftime('%B %Y')+'</option>' for m in sorted({x[:7] for v in events.values() for x in v[2:4]}))
css+='.regionlink{padding:7px 11px;border-radius:10px;background:#e2edff;font-size:14px}nav{margin:14px 0}article h2:first-child{margin-top:0}'
hub='''<header><div class="tag">BRITISH COLUMBIA · 2026–27</div><h1>BC Minor Hockey Tournaments</h1>Find a tournament, check a score or share your pool’s schedule.</header><nav><input id="query" type="search" aria-label="Search tournaments" placeholder="Tournament or team"><select aria-label="Age group" id="age"><option value="">All ages</option>'''+''.join('<option>'+x+'</option>' for x in sorted(ages,key=lambda x:int(x[1:])))+'</select><select aria-label="Region" id="region"><option value="">All BC regions</option>'+''.join('<option>'+esc(r)+'</option>' for r in sorted(set(regions.values())))+'</select><select id="month" aria-label="Month"><option value="">All months</option>'+month_options+'</select><select id="coverage" aria-label="Score coverage"><option value="">All coverage</option>'+coverage_options+'</select></nav><p id="empty"    hidden>No matching schedules. Try another age or tournament name.</p>'
hub=hub.replace('</header>', '</header>'+tp.region_nav()+tp.browse(by_age,by_city),1)
top=hub
for i,group in enumerate(groups):
    if sections[i]:hub+=f'<section><h2>{group}</h2><div class="grid">'+''.join(x[2] for x in sorted(sections[i],reverse=i==2))+'</div></section>'
filters='''<script>
const weekendParam=new URLSearchParams(location.search).get('weekend')
const weekendStart=/^20[0-9]{2}-[0-9]{2}-[0-9]{2}$/.test(weekendParam)&&Number.isFinite(Date.parse(weekendParam))?weekendParam:null
const weekendEnd=weekendStart?new Date(Date.parse(weekendStart)+172800000).toISOString().slice(0,10):null
const q=document.querySelector('#query'),age=document.querySelector('#age'),region=document.querySelector('#region'),month=document.querySelector('#month'),coverage=document.querySelector('#coverage');function filter(){let total=0;for(const s of document.querySelectorAll('section')){let count=0;for(const c of s.querySelectorAll('article')){c.hidden=!!((weekendStart&&(c.dataset.start>weekendEnd||c.dataset.end<weekendStart))||c.dataset.exclude||(coverage.value&&coverage.value!==c.dataset.coverage)||(month.value&&!c.dataset.month.split(" ").includes(month.value))||(age.value&&!c.dataset.age.split('/').includes(age.value))||(region.value&&region.value!==c.dataset.region)||!(c.textContent+' '+c.dataset.search).toLowerCase().includes(q.value.trim().toLowerCase()));if(!c.hidden)count++}s.hidden=!count;total+=count}document.querySelector('#empty').hidden=!!total}q.oninput=age.onchange=region.onchange=month.onchange=coverage.onchange=filter
if(weekendStart){
 document.querySelector('h1').textContent='Weekend tournaments · '+weekendStart+' to '+weekendEnd
 const reset=document.createElement('a');reset.href='/tournaments/';reset.textContent='Show all dates'
 document.querySelector('#saved').append(reset);filter()
}
</script>'''
hub+=filters
hub+='<h2>Official directories</h2><article>Find sanctioned events in <a href="https://www.bchockey.net/member-info/tournaments">BC Hockey’s directory ↗</a> or check <a href="https://viaha.org/resources/tournaments">Vancouver Island tournament listings ↗</a>. Confirm dates with the host. Score coverage depends on the organizer.</article>'
page('/tournaments/','BC Minor Hockey Tournaments | 2026–27 Schedules & Scores',hub+LIVE,'Find BC minor hockey tournaments by date, age and region. Browse upcoming events, game schedules, standings and results across British Columbia.')
for region in tp.REGIONS:
    region_title=region+' Minor Hockey Tournaments'
    intro=top.replace('BC Minor Hockey Tournaments',esc(region_title),1)
    intro=re.sub('<select aria-label="Region".*?</select>', '<input type="hidden" id="region" value="">',intro)
    intro=intro.replace('<header>', '<header><a href="/tournaments/">All BC tournaments</a>',1)
    for i,group in enumerate(groups):
        matches=[x for x in sections[i] if 'data-region="'+esc(region)+'"' in x[2]]
        if matches:intro+=f'<section><h2>{group}</h2><div class="grid">'+''.join(x[2] for x in sorted(matches,reverse=i==2))+'</div></section>'
    page(tp.regional(region),region_title+' · 2026–27',intro+filters+LIVE,'Browse 2026–27 minor hockey tournaments in '+region+'. Find dates, age divisions, schedules, results and official organizer links.',region)
for kind,lookup in [('city',by_city),('age',by_age)]:
    tp.directories(page,top,sections,groups,filters,LIVE,kind,lookup)
for path,links in attached.items():
    p=root/path.strip('/')/'index.html'
    if p.exists():p.write_text(p.read_text().replace('</h1>','</h1><p>Tournaments · '+' · '.join(sorted(links))+'</p>',1))
assert len(urls)==len(set(urls))
(root/'tournament-sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(url)+'</loc></url>' for url in urls)+'</urlset>')
robots=root/'robots.txt'
if robots.exists() and 'tournament-sitemap.xml' not in robots.read_text():
    robots.write_text(robots.read_text().rstrip()+'\nSitemap: https://rinkrank.net/tournament-sitemap.xml\n')
p=root/'sitemap.xml';p.write_text(p.read_text().replace('</urlset>',''.join('<url><loc>'+url+'</loc></url>' for url in urls)+'</urlset>'))
(root/'tournament-calendar.json').write_text(json.dumps(calendar,sort_keys=True))
if robots.exists() and 'upcoming-tournaments.xml' not in robots.read_text():
    robots.write_text(robots.read_text().rstrip()+'\nSitemap: https://rinkrank.net/upcoming-tournaments.xml\n')
p=root/'v2/index.html'
link='<a href="/tournaments/">Tournaments</a>'
home=p.read_text().replace('<a href="/weekly/">',link+' · <a href="/weekly/">')
home=home.replace('</head>',tp.FEATURE_CSS+'</head>',1)
home=home.replace('</header>','</header>'+tp.feature(len(sections[0]),len(sections[1]),tp.weekend(calendar,dt.date.fromisoformat(today))),1)
p.write_text(home)
print('Tournament schedules',len(events),'games',sum(map(len,games.values())),'linked teams',len(attached))
