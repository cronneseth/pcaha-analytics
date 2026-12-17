"""Read a private checkout's data folder. Never include raw exports in public assets."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,json,re,math
def norm(x):
    if x.upper()=='NORTH SHORE WINTER CLUB MHA (1) U18 A1 TIER 2':x='North Shore Winter Club MHA U18 A1 Tier 1'
    return re.sub('[^A-Z0-9]','',re.sub(r'\(\d+\)\s*(?=U\d)','',x.upper()))
def load(root):
    return {p.stem:json.loads(p.read_text()) for p in Path(root).glob('u*.json')}
def join(divs,source):
    from batches import game_source
    with game_source(source) as path:
        return validated(divs,path)

def validated(divs,source):
    lookup=defaultdict(list); games={};teams={};counts=Counter(); report=Counter()
    for d,D in divs.items():
        for t in D['teams'].values():
            key=d+':'+str(t['id'])
            if t['rg']!='visitor': teams[key]=t
            for g in t['log']:
                if not g['h'] or g['k']!='League' or D['schedules'][str(g['s'])]['t']!='League':continue
                away=D['teams'][str(g['o'])]
                pair=key,d+':'+str(g['o'])
                counts.update(pair)
                games[g['g']]=(g,pair)
                lookup[g['d'],norm(t['n']),norm(away['n'])].append(g['g'])
    stats=defaultdict(dict);bad=set();ids={}
    with open(source,encoding='utf-8-sig',newline='') as f:
        rows=csv.DictReader(f)
        required=set('game_id date team side opponent jersey pos goals assists points pim'.split())
        if not required.issubset(rows.fieldnames or []):raise ValueError('Unexpected player_games.csv header')
        for r in rows:
            report['rows']+=1
            side={'home':0,'away':1,'h':0,'a':1}.get(r['side'].lower())
            if side is None:report['invalid_side']+=1;continue
            names=[norm(r['team']),norm(r['opponent'])]
            if side:names.reverse()
            candidates=lookup.get((r['date'],*names),[])
            if len(candidates)>1:
                candidates=[i for i in candidates if str(i)==r['game_id']]
            if len(candidates)!=1:report['unmatched']+=1;continue
            gid=candidates[0]
            try:
                actual=int(r['game_id'])
                if actual<=0 or (gid<10000000 and gid!=actual):raise ValueError()
                if actual in ids and ids[actual]!=gid:bad.add(ids[actual]);raise ValueError()
                ids[actual]=gid
                num=int(r['jersey']);pos=r['pos'].strip().upper()
                values=tuple(int(r[k]) for k in ('goals','assists','points','pim'))
                if not 0<=num<=99 or not re.fullmatch('[A-Z/?-]{0,8}',pos) or min(values)<0 or sum(values[:2])!=values[2]:raise ValueError()
                k=(side,num,pos)
                if k in stats[gid]:
                    if stats[gid][k]!=(actual,values):raise ValueError()
                    report['duplicates']+=1
                stats[gid][k]=(actual,values)
            except (ValueError,TypeError):bad.add(gid)
    totals=defaultdict(dict);coverage=Counter();features={}
    for gid,players in stats.items():
        g,pair=games[gid]
        sides=[[(j,p,v) for (s,j,p),(_,v) in players.items() if s==i] for i in (0,1)]
        if gid in bad or len({v[0] for v in players.values()})!=1 or any(not a or sum(x[2][0] for x in a)!=score or sum(x[2][1] for x in a)>2*score for a,score in zip(sides,[g['gf'],g['ga']])):
            bad.add(gid);continue
        coverage.update(pair)
        for key,side in zip(pair,sides):
            features[gid,key]=(sum(v[0]>0 for _,_,v in side),sum(v[1] for _,_,v in side),sum(v[3] for _,_,v in side))
            for j,p,v in side:
                old=totals[key].get((j,p),[0]*5)
                totals[key][j,p]=[a+b for a,b in zip(old,(1,*v))]
    for k,t in teams.items():
        rows=[[j,p,*v] for (j,p),v in totals[k].items()]
        t['leaders']={'covered':coverage[k],'played':counts[k],'rows':sorted(rows,key=lambda x:(-x[5],-x[3],x[0],x[1]))}
    report.update({'teams':len(teams),'verified':len(features)//2,'quarantined':len(bad),'league_games':len(games)})
    return dict(report),features

def audit(divs,features):
    # Use the five immediately preceding league games. No fill-in for missing data.
    test=[]
    for d,D in divs.items():
        for g in D['track']:
            if g['src']!='p' or D['schedules'][str(g['s'])]['t']!='League':continue
            def prior(i):
                t=D['teams'][str(i)]
                hist=sorted([x for x in t['log'] if x['k']=='League' and x['d']<g['d']],key=lambda x:x['d'])[-5:]
                a=[features.get((x['g'],d+':'+str(i))) for x in hist]
                if len(a)==5 and all(a):return [sum(v)/5 for v in zip(*a)]
            h,a=prior(g['h']),prior(g['a'])
            if h and a:
                p=g['ph']/(g['ph']+g['pa']+g['pt'])
                diff=[x-y for x,y in zip(h,a)]
                shift=.06*diff[0]+.025*diff[1]-.012*diff[2]
                q=p/(p+(1-p)*math.exp(-max(-.25,min(.25,shift))))
                y=int(g['hs']>g['as'])
                test.append(((p-y)**2,(q-y)**2))
    return {'eligible':len(test),'home_win_brier':[sum(v)/len(v) for v in zip(*test)] or None}

def enrich(root, source):
    divs=load(root)
    report,features=join(divs,source)
    print('League validation',report)
    print('Shadow forecast, home-win Brier, baseline then challenger',audit(divs,features))
    for div,D in divs.items():
        print(div,audit({div:D},features))
        for t in D['teams'].values():
            board=t.get('leaders')
            if not board:continue
            history=sorted((g for g in t['log'] if g['k']=='League' and
                (g['g'],div+':'+str(t['id'])) in features),key=lambda g:g['d'])
            if not history:continue
            board['through']=history[-1]['d']
            board['depth']=round(sum(features[g['g'],div+':'+str(t['id'])][0] for g in history)/len(history),1)
            board['pim']=round(sum(r[6] for r in board['rows'])/len(history),1)
            # Aggregate by sweater, even if position changes.
            totals=defaultdict(lambda:[0]*5)
            for number,pos,*values in board['rows']:
                totals[number]=[x+y for x,y in zip(totals[number],values)]
            board['rows']=sorted([[n,*v] for n,v in totals.items() if v[3] or v[4]],
                                 key=lambda r:(-r[4],-r[2],r[0]))
            goals=sum(r[2] for r in board['rows'])
            top=sorted(board['rows'],key=lambda r:-r[2])[:2]
            if goals:
                board['share']=round(100*sum(r[2] for r in top)/goals)
                board['top']=[r[0] for r in top if r[2]]
        Path(root,div+'.json').write_text(json.dumps(D,separators=(',',':')))
