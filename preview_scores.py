"""Build the review-only RinkRank results view. No raw feed in public/."""
import json, os, re, sys
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0,'scripts')
from model import fit

def fetch():
    if os.getenv('CONTEXT') not in ('deploy-preview','production'):
        if os.getenv('NETLIFY') or len(sys.argv)!=2:
            raise RuntimeError('Use only in an approved Netlify build or with a local test fixture')
        return json.loads(Path(sys.argv[1]).read_text())
    return json.loads(Path('scores/PCAHA-all.json').read_text())

def norm(s):
    return re.sub('[^A-Z0-9]','',re.sub(r' \(\d+\) (?=U\d)',' ',s.upper()))

feed=fetch()
ids=set()
for r in feed:
    key=r['season'],r['game_id']
    if key in ids or not key[1] or r['status'] not in ('FINAL','FINAL/OT','FINAL/SO'):
        raise ValueError('Duplicate or invalid game')
    ids.add(key)
    for side in ['home','away']:
        score=r[side+'_score']
        if type(score)!=int or score<0: raise ValueError('Invalid score')
import datetime as dt, tempfile, hashlib, subprocess
from zoneinfo import ZoneInfo
from collections import defaultdict
import build
root=Path('scores') if os.getenv('NETLIFY') else Path(sys.argv[1]).parent
calendar=json.loads((root/'PCAHA-schedule.json').read_text())
snapshot=json.loads((root/'PCAHA-standings.json').read_text())
assert snapshot['season']=='2026-27'
official=snapshot['leagues']
through=calendar['through']
today=dt.datetime.now(build.TZ).date().isoformat()
if through<today or not calendar['games']: raise ValueError('Schedule is stale or empty')
tmp=tempfile.TemporaryDirectory()
src=Path(tmp.name)
def write(file,val):
    p=src/file
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(val))
write('cache/game-sheets.json',{'items':{}})
write('meta/last-scrape.json',{'season':'2026-27','timestamp':calendar['as_of']})
meta={}
archives={}
reviews={}
reports={(r['season'],r['game_id']):r for r in json.loads(Path('scripts/reported_scores.json').read_text())}
reported=set()
scheduled={(r['season'],r['game_id']):r for r in calendar['games']}
def game_key(key):
    return int(hashlib.sha256(key.encode()).hexdigest()[:12],16)+10000000
for div in build.DIVS:
    D=json.loads(Path('site/data/'+div+'.json').read_text())
    archives[div]=D
    teams={int(k):t for k,t in D['teams'].items()}
    names=defaultdict(set)
    schedules={int(k):v for k,v in D['schedules'].items()}
    for sid,s in schedules.items():
        meta[sid]=dict(id=sid,name=s['n'],scheduleType=s['t'])
    # Official league guests may also have a home profile in another division.
    # Keep their games in this league without duplicating the ranked profile.
    for sid in schedules:
        for t in official.get(str(sid),{}).get('teams',{}).values():
            if t.get('teamName'):
                teams.setdefault(int(t['teamId']),dict(n=t['teamName'],log=[],fut=[]))
    for i,t in teams.items():names[norm(t['n'])].add(i)
    if div=='u18' and teams[178646]['n']=='North Shore Winter Club MHA U18 A1 Tier 1':
        names[norm('North Shore Winter Club MHA U18 A1 Tier 2')].add(178646)
    byname={s['n'].strip():sid for sid,s in schedules.items() if s['t']=='League' and s['n']}
    # Match changed team names by official ID within the same league.
    current_names=defaultdict(lambda: defaultdict(set))
    for sid in byname.values():
        for row in official.get(str(sid),{}).get('teams',{}).values():
            tid=int(row['teamId'])
            if tid in teams and row.get('teamName'):
                current_names[sid][norm(row['teamName'])].add(tid)
    members=defaultdict(dict)
    for p in D['projections']:
        if p['kind']=='League':
            for group in p['groups']:
                for t in group['rows']:members[p['s']][t['id']]=group['name']
    games=defaultdict(list)
    used=set()
    def put(gid,sid,d,h,a,x=None,y=None,st=None,arena=None,decision=None):
        assert gid not in used and h!=a
        used.add(gid)
        games[sid].append(dict(id=gid,date=d,homeTeamId=h,awayTeamId=a,homeTeamName=teams[h]['n'],awayTeamName=teams[a]['n'],homeScore=x,awayScore=y,status='scheduled' if x is None else 'final',startTime=st,arena=arena,decidedBy=decision))
    archiveIDs=defaultdict(set)
    timed={}
    # Confirmed from the published league schedule before the doubleheader.
    known_starts={('2026-27','U13L4404'):'2026-12-19T16:30:00+00:00',
                  ('2026-27','U13L4447'):'2026-12-19T22:15:00+00:00'}
    def fixture_id(row,d,h,a):
        start=row.get('start') or known_starts.get((row['season'],row['game_id']))
        candidates=archiveIDs[d,h,a]
        gid=next(iter(candidates)) if len(candidates)==1 else None
        if start:
            gid=timed.get((d,h,a,dt.datetime.fromisoformat(start.replace('Z','+00:00'))),gid)
        return gid if gid and gid not in used else game_key(row['game_id'])
    for i,t in teams.items():
        for x in t['log']:
            if not x['h'] or x['o'] not in teams:continue
            if x['d']<'2026-11-30' or x['k']!='League':
                put(x['g'],x['s'],x['d'],i,x['o'],x['gf'],x['ga'],decision=x.get('x'))
            else:archiveIDs[x['d'],i,x['o']].add(x['g'])
        for d,o,home,arena,prob,st,gid in t['fut']:
            if not home or o not in teams:continue
            archiveIDs[d,i,o].add(gid)
            if st:timed[d,i,o,dt.datetime.fromisoformat(st.replace('Z','+00:00'))]=gid
    fresh=[];missing=0;counts=defaultdict(Counter)
    for r in feed:
        if (r['season'],r['age_group'],r['game_type'])!=('2026-27',div.upper(),'League'):continue
        sid=byname.get(r['schedule'][7:].strip())
        h,a=[names[norm(r[k+'_team'])] | current_names[sid][norm(r[k+'_team'])] for k in ('home','away')]
        if sid is None or len(h)!=1 or len(a)!=1:
            missing+=1
            continue
        h,a=next(iter(h)),next(iter(a))
        d,x,y=r['date'],r['home_score'],r['away_score']
        gid=fixture_id(r,d,h,a)
        report=reports.get((r['season'],r['game_id']))
        if report:gid=report['id']
        put(gid,sid,d,h,a,x,y,decision=r['status'][6:] or None)
        fresh.append([d,h,a,x,y,r['flight'],r['status'][5:]])
        for i,m in ((h,x-y),(a,y-x)):
            counts[i]['W' if m>0 else 'L' if m<0 else 'T']+=1
            members[sid].setdefault(i,r['flight'])
    for key,r in reports.items():
        if key in ids or key[0]!='2026-27' or r['age_group']!=div.upper():continue
        d,h,a,sid=r['date'],r['home_id'],r['away_id'],r['schedule_id']
        if d>today or (key in scheduled and scheduled[key]['date']!=d):continue
        if any(row[:3]==[d,h,a] for row in fresh):continue
        x,y=r['home_score'],r['away_score']
        assert all(type(n)==int and n>=0 for n in (x,y))
        put(r['id'],sid,d,h,a,x,y)
        reported.add(r['id'])
        ids.add(key)
        fresh.append([d,h,a,x,y,r['flight'],' (team reported)'])
        for i,m in ((h,x-y),(a,y-x)):
            counts[i]['W' if m>0 else 'L' if m<0 else 'T']+=1
            members[sid].setdefault(i,r['flight'])
    unknown=0
    # A renumbered PCAHA fixture can appear under two IDs in the same draw.
    # Keep doubleheaders with different starts and distinct league schedules.
    fixture_slots=set()
    for r in calendar['games']+calendar.get('awaiting',[]):
        if r['age_group']!=div.upper() or r['season']!='2026-27':continue
        h,a,sid,d=r['home_id'],r['away_id'],r['schedule_id'],r['date']
        if (r['season'],r['game_id']) in ids:continue
        if h not in teams or a not in teams or sid not in schedules:
            unknown+=1;continue
        slot=(sid,d,h,a,r['start'],r['arena'].strip().casefold())
        if r['start'] and slot in fixture_slots:continue
        fixture_slots.add(slot)
        for i in (h,a):members[sid].setdefault(i,r['flight'])
        gid=fixture_id(r,d,h,a)
        if gid not in used:put(gid,sid,d,h,a,st=r['start'],arena=r['arena'])
    for i,t in teams.items():
        for d,o,home,arena,prob,st,gid in t['fut']:
            if d<=through or not home or o not in teams or gid in used:continue
            common=[s for s,m in members.items() if i in m and o in m]
            if len(common)==1:put(gid,common[0],d,i,o,st=st,arena=arena)
    standings={}
    for sid,group in members.items():
        if not games.get(sid):continue
        rows=official[str(sid)]['teams']
        assert rows and all(str(i)==str(t['teamId']) for i,t in rows.items())
        dates=[g['date'] for g in games[sid]]
        standings[sid]=dict(scheduleName=schedules[sid]['n'],scheduleType='League',startDate=min(dates),endDate=max(dates),teams=list(rows.values()),built=False)
    if not fresh:raise ValueError('No new feed matches')
    print(div,len(fresh),'matched finals;',missing,'missing;',unknown,'unmatched fixtures',flush=True)
    reviews[div]=fresh,counts,missing,unknown
    write('games/'+div+'.json',games)
    write('standings/'+div+'.json',standings)
write('meta/schedules.json',list(meta.values()))
# Preserve established category and association labels without collecting rosters.
source=Path('scripts/build.py').read_text()
marker='    # ---- ratings'
assert source.count(marker)==1
source=source.replace(marker,"""    for tid,info in team.items():
        old=archives[div]['teams'].get(str(tid))
        if not old:
            info['rg']='visitor'
            info['guest']=True
            continue
        info.update(name=old['n'],assoc=old['a'],cat=old['c'],group=info.get('group') or old['grp'],league=old['lg'],rg=old['rg'],tier=old['tier'])
"""+marker)
# Retain an unranked fixture opponent with no finals. Use the model's existing
# unknown-team baseline, never transplant ratings from the other division.
needle = "        if not t or not rt:\n            continue"
assert source.count(needle)==1
source=source.replace(needle,"""        if not t or not rt:
            if not info.get('guest') or not team_scheds[tid]:
                continue
            t=T[tid]
            avg=math.exp(model.base)
            rt=(avg,avg,0.0)""")
source=source.replace("for v in model.team_uncertainty(tid)]","for v in model.team_uncertainty(tid)] if model.has(tid) else None")
scope={'__file__' :str(Path('scripts/build.py').resolve()),'__name__':'review_model','archives':archives}
exec(compile(source,'scripts/build.py','exec'),scope)
sys.argv=['build.py',str(src),'public']
scope['main']()
for div,(fresh,counts,missing,unknown) in reviews.items():
    path=Path('public/data/'+div+'.json')
    D=json.loads(path.read_text())
    D['reported']=sorted({g['g'] for t in D['teams'].values() for g in t['log'] if g['g'] in reported})
    for t in D['teams'].values():
        for g in t['log']:
            if g['g'] in reported:g['reported']=True
    for league in D['projections']:
        if league['kind']!='League':continue
        rows=official[str(league['s'])]['teams']
        for group in league['groups']:
            for r in group['rows']:
                o=rows[str(r['id'])]
                assert (r['pts'],r['sp'])==(o['points'],o['sportsmanshipPoints'])
                r['rk']=o['rank']
    table=[[i,c['W'],c['L'],c['T'],D['teams'][str(i)]['net']] for i,c in counts.items()]
    D['review']=dict(games=sorted(fresh,reverse=True),table=sorted(table,key=lambda t:-t[4]),missing=missing,unknown=unknown)
    assert all(str(g[k]) in D['teams'] for g in D['upcoming'] for k in ('h','a'))
    assert all(t['lgp']==t['w']+t['l']+t['t'] for t in D['teams'].values())
    path.write_text(json.dumps(D,separators=(',',':')))
page=Path('public/index.html')
html=page.read_text()
def patch(old,new):
    global html
    if html.count(old)!=1: raise ValueError('Template changed: '+old[:35])
    html=html.replace(old,new)
if os.getenv('CONTEXT') != 'production': patch('</head>','<meta name="robots" content="noindex,nofollow"></head>')
patch("const VIEWS = [","const VIEWS = [['results','Latest scores'],")
patch('(home|rankings|week','(results|home|rankings|week')
patch("  render();\n})();","  if (!location.hash) history.replaceState(null,'','#'+S.div+'-results');\n  render();\n})();")
patch("  $('#notice').innerHTML = staleNotice();","""  $('#notice').innerHTML = '<p class="note"><b>REVIEW ONLY</b> · <a href="#'+S.div+'-results">Latest scores</a> · Ratings and forecasts use league finals and a rolling schedule through THROUGH. Later fixtures come from the archive. PCAHA standings include published sportsmanship points (SP) where awarded. No new game sheets or roster data.</p>';""")
patch("  else if (S.view === 'games') app.innerHTML = viewGames(D);","""  else if (S.view === 'results') app.innerHTML = review(D);
  else if (S.view === 'games') app.innerHTML = viewGames(D);""")
patch('Game results come from the public','Ratings use updated PCAHA league results. Archived game results come from the public')
patch('async function render() {',r"""
function review(D) {
  const {games,table,missing}=D.review;
  const ok=i=>D.teams[i] && inLevel(D.teams[i].c);
  const list=games.filter(g=>ok(g[1])||ok(g[2]));
  const rows=table.filter(t=>ok(t[0]));
  const name=i=>'<a href="#'+S.div+'-team-'+i+'">'+esc(D.teams[i].n)+'</a>';
  const groups=[...new Set(rows.map(r=>D.teams[r[0]].c))].sort();
  return '<p class="eyebrow">League results · '+esc(D.div)+' · '+esc(levelName())+'</p><h1>Latest scores</h1>'+
    (missing?'<p class="note">'+missing+' unmatched games omitted in this age group.</p>':'')+
    (!list.length?'<p class="lede">No league finals for this selection. Try a different age group, level or gender.</p>':
    '<p class="lede">'+list.length+' finals from '+esc(list[list.length-1][0])+' through '+esc(list[0][0])+'. <a href="#reviewTable" onclick="document.getElementById(\'reviewTable\').scrollIntoView();return false">See team records ↓</a></p>'+
    '<div class="controls"><input type="search" aria-label="Filter by team or flight" placeholder="Filter by team or flight" style="padding:12px;width:min(100%,390px);font:inherit;border:1px solid var(--line);border-radius:8px;background:var(--board);color:var(--ink)" oninput="filterReview(this.value)"></div><p class="note" id="matches" aria-live="polite"></p>'+
    '<div class="tframe"><table><thead><tr><th class="l">Date</th><th class="l">Away</th><th>Final</th><th class="l">Home</th><th class="l">Flight</th></tr></thead><tbody>'+
    list.map(([d,h,a,x,y,f,s])=>'<tr data-review><td class="l num">'+esc(d.slice(5))+'</td><td class="l team">'+name(a)+'</td><td class="num"><b>'+y+' – '+x+'</b> '+esc(s.slice(1))+'</td><td class="l team">'+name(h)+'</td><td class="l">'+esc(f||'—')+'</td></tr>').join('')+
    '</tbody></table></div><h2 id="reviewTable" style="scroll-margin-top:180px">Team records</h2><p class="note">W–L–T covers the league games above. Strength is expected goal differential against an average opponent. RinkRank fits its model to archived team logs before November 30 and league finals since then, without last season’s roster estimates. These are provisional ratings.</p>'+
    groups.map(c=>'<h3>'+esc(c)+'</h3><div class="tframe"><table><thead><tr><th class="l">Team</th><th>W</th><th>L</th><th>T</th><th>Strength</th></tr></thead><tbody>'+rows.filter(r=>D.teams[r[0]].c===c).map(([i,w,l,t,v])=>'<tr data-review><td class="l team">'+name(i)+'</td><td>'+w+'</td><td>'+l+'</td><td>'+t+'</td><td class="num">'+v.toFixed(2)+'</td></tr>').join('')+'</tbody></table></div>').join(''));
}
function filterReview(q){
  let count=0;
  document.querySelectorAll('tr[data-review]').forEach(r=>{
    r.hidden=!r.textContent.toLowerCase().includes(q.trim().toLowerCase());
    if(!r.hidden && r.cells[2].querySelector('b')) count++;
  });
  document.getElementById('matches').textContent=q?count+' matching finals':'';
}
async function render() {""")
# Game sheets are unavailable. Avoid presenting missing values as zero.
a=html.index('<section class="panel"><h2 style="margin-top:0">Goals by period')
b=html.index('</section>',a)
html=html[:a]+'''<section class="panel"><h2 style="margin-top:0">About these numbers</h2><p class="note">Records use league finals. Strength and form combine earlier results with new league scores. The feed does not include penalties, power plays or period totals.</p>'''+html[b:]
html=re.sub('<tr><td class="l">Different goal scorers.*?</tr>','',html)
html=html.replace(' (assumed until results come in)',' (estimated without sportsmanship points)')
html=html.replace('The remaining games are played out','The known remaining league games are played out')
html=html.replace('No new game sheets or roster data.', 'No game sheets or roster estimates. Last check: CHECKED.')
html=html.replace('CHECKED',dt.datetime.fromisoformat(calendar['as_of']).astimezone(build.TZ).strftime('%b %d, %Y at %-I:%M %p Pacific'))
html=html.replace('const {games,table,missing}=D.review;', 'const {games,table,missing,unknown}=D.review;').replace('(missing?\'<p class="note">\'', """(unknown?'<p class="note">'+unknown+' upcoming games have an unverified team or schedule and are excluded.</p>':'')+(missing?'<p class="note">'""")
html=html.replace('started ? (b.pts - a.pts)', 'started ? (a.rk - b.rk) || (b.pts - a.pts)').replace('started ? i + 1', 'started ? (r.rk || i + 1)')
html=html.replace('p.ps.sp ? `<th class="hide-sm">','p.ps.sp ? `<th>').replace('p.ps.sp ? `<td class="num hide-sm">','p.ps.sp ? `<td class="num">').replace('plus 1 sportsmanship point a game','plus published SP (already included in Pts)')
html=html.replace('PCAHA standings include published','<a href="https://games.pcaha.ca/standings" target="_blank" rel="noopener">PCAHA standings</a> include published')
html=html.replace('<th class="l">Team</th><th>${tipSpan(\'pts\', \'Pts\')}</th>${p.ps.sp','<th title="Current PCAHA rank">RK</th><th class="l">Team</th><th>${tipSpan(\'pts\', \'Pts\')}</th>${p.ps.sp')
html=html.replace('return `<tr><td class="l team">${t ? `<a href="#${S.div}-team-${t.id}">${esc(t.n)}</a>` : r.id}</td><td class="num">${r.pts}', 'return `<tr><td class="num">${r.rk || "–"}</td><td class="l team">${t ? `<a href="#${S.div}-team-${t.id}">${esc(t.n)}</a>` : r.id}</td><td class="num">${r.pts}')
assert html.count('Current PCAHA rank')==html.count('r.rk || "–"')==1

if os.getenv('CONTEXT')=='production':
    html=html.replace('<b>REVIEW ONLY</b> · ','')
    if today < '2026-12-23':
        html=html.replace('<div class="wrap" id="notice">', """<aside style="background:#e2f5ee;color:#104d40;padding:8px 16px;text-align:center;font:500 14px/1.4 system-ui"><strong>We’re back!</strong> Scores, standings and projections are updating nightly again.</aside><div class="wrap" id="notice">""")
notice='<div class="wrap" id="notice"></div>'
footer='<footer class="wrap" id="foot"></footer>'
assert html.count(notice)==html.count(footer)==1
html=html.replace(notice,'').replace(footer,footer+'\n'+notice)
route="  if (!S.index.divisions.some(d => d.id === S.div)) S.div = S.index.divisions[0].id;"
patch(route,route+"\n  $('#notice a').href = '#' + S.div + '-results';")
# Keep each game link specific to its matchup. Retire the comeback copy with the banner.
html=html.replace('data-title="${esc(title)}">Share</button>', '''data-title="${esc(title)}">${key.includes('-game-') ? 'Share game preview' : 'Share'}</button>''')
if today < '2026-12-23':
    html=html.replace('Where does your team rank? The best place to follow your PCAHA team: flight standings, scouting reports on every opponent and battle previews. Free, no sign-up.', 'RinkRank is back! PCAHA scores are updating again. Check your flight standings and preview your next matchup.')
    html=html.replace('Hockey rankings and game previews','RinkRank is back — catch up on PCAHA scores')
    html=html.replace('Know another hockey parent? Share RinkRank with your team chat.','Let your team chat know that PCAHA scores are updating again.')
page.write_text(html.replace('THROUGH',through))

# This postprocessing step never changes ratings or published forecasts.
from leaders import enrich
if (root/'league-stats.json').exists():
    enrich('public/data',root/'league-stats.json')
