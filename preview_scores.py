"""Build the review-only RinkRank results view. No raw feed in public/."""
import json, os, pathlib, re, subprocess, sys, tempfile
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0,'scripts')
from model import fit

def fetch():
    if os.getenv('CONTEXT') != 'deploy-preview':
        if os.getenv('NETLIFY') or len(sys.argv)!=2:
            raise RuntimeError('Use only on a deploy preview or with a local test fixture')
        return json.loads(Path(sys.argv[1]).read_text())
    with tempfile.TemporaryDirectory() as temp:
        known=Path(temp).with_suffix('.hosts')
        known.write_text('github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl\n')
        os.environ['GIT_SSH_COMMAND']=f'ssh -o StrictHostKeyChecking=yes -o UserKnownHostsFile={known} -o BatchMode=yes'
        subprocess.run(['git','clone','--quiet','--depth','1','--branch','main',
                        'git@github.com:cronneseth/pcaha-scores.git',temp],check=True,timeout=90)
        print('Score revision',subprocess.check_output(['git','-C',temp,'rev-parse','--short','HEAD'],text=True).strip())
        return json.loads((Path(temp)/'PCAHA-all.json').read_text())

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
for div in ('u11','u13','u15','u17','u18'):
    path=Path('public/data/'+div+'.json')
    D=json.loads(path.read_text())
    teams={int(k):t for k,t in D['teams'].items()}
    names=defaultdict(set)
    history={}
    for i,t in teams.items():
        names[norm(t['n'])].add(i)
        for x in t['log']:
            if x['h'] and x['d']<'2026-11-30':
                history[x['g']]=(i,x['o'],x['gf'],x['ga'])
    # Same U18 A1 club and opponents on Nov 30, Dec 8 and Dec 11.
    if div=='u18' and teams[178646]['n']=='North Shore Winter Club MHA U18 A1 Tier 1':
        names[norm('North Shore Winter Club MHA U18 A1 Tier 2')].add(178646)
    games=[]; missing=0
    counts=defaultdict(Counter)
    for r in feed:
        if (r['age_group'],r['game_type'],r['season'])!=(div.upper(),'League','2026-27'): continue
        h,a=[names[norm(r[s+'_team'])] for s in ('home','away')]
        if len(h)!=1 or len(a)!=1 or h==a:
            missing+=1
            continue
        h,a=next(iter(h)),next(iter(a))
        hs,away=r['home_score'],r['away_score']
        games.append([r['date'],h,a,hs,away,r['flight'],r['status'][5:]])
        for team,margin in ((h,hs-away),(a,away-hs)):
            counts[team]['W' if margin>0 else 'L' if margin<0 else 'T']+=1
    if not games: raise ValueError('No matched finals for '+div)
    sample=list(history.values())+[g[1:5] for g in games]
    model=fit([dict(homeTeamId=h,awayTeamId=a,homeScore=x,awayScore=y) for h,a,x,y in sample])
    table=[[i,c['W'],c['L'],c['T'],round(model.team_summary(i)[2],2)] for i,c in counts.items()]
    D['review']=dict(games=sorted(games,reverse=True),table=sorted(table,key=lambda t:-t[4]),missing=missing)
    print(div,len(games),'linked,',missing,'unmatched,',len(history),'earlier games')
    path.write_text(json.dumps(D,separators=(',',':')))
page=Path('public/index.html')
html=page.read_text()
def patch(old,new):
    global html
    if html.count(old)!=1: raise ValueError('Template changed: '+old[:35])
    html=html.replace(old,new)
patch('</head>','<meta name="robots" content="noindex,nofollow"></head>')
patch("const VIEWS = [","const VIEWS = [['results','Latest scores'],")
patch('(home|rankings|week','(results|home|rankings|week')
patch("  render();\n})();","  if (!location.hash) history.replaceState(null,'','#'+S.div+'-results');\n  render();\n})();")
patch("  $('#notice').innerHTML = staleNotice();","""  $('#notice').innerHTML = '<p class="note"><b>REVIEW ONLY</b> · <a href="#'+S.div+'-results">Latest scores</a> uses the new league feed. Other sections show the archived snapshot, including team profiles and projections.</p>';""")
patch("  else if (S.view === 'games') app.innerHTML = viewGames(D);","""  else if (S.view === 'results') app.innerHTML = review(D);
  else if (S.view === 'games') app.innerHTML = viewGames(D);""")
patch('Game results come from the public','Latest scores use PCAHA league finals. Archived game results come from the public')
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
    '</tbody></table></div><h2 id="reviewTable" style="scroll-margin-top:180px">Team records</h2><p class="note">W–L–T covers the league games above. Strength is expected goal differential against an average opponent. This preview fits RinkRank’s model to archived team logs before November 30 and league finals since then, without last season’s roster estimates. These are provisional ratings.</p>'+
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
page.write_text(html)
