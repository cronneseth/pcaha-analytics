"""Geographic directories, game histories and league-only editorial summaries."""
import datetime as dt
from collections import defaultdict, Counter
from html import escape as e
from itertools import groupby
from crests import badge
from share import short
from discovery import a, club, panel, slug
from guide import TOPICS

# Explicit club associations, not arena geocoding or registration boundaries.
COMMUNITIES = {
    'Vancouver': ['Vancouver Thunderbird MHA','Vancouver MHA','Vancouver Female IHA','Arbutus Club'],
    'Burnaby': ['Burnaby MHA','Burnaby Female IHA','Burnaby Winter Club'],
    'Richmond': ['Richmond Jets MHA','Richmond Ravens'],
    'New Westminster': ['NEW Westminster MHA'],
    'North Vancouver': ['North Vancouver MHA','North Shore Female IHA','North Shore Winter Club MHA','North Shore Winter Club MHA Female'],
    'West Vancouver': ['West Vancouver MHA','Hollyburn MHA'],
    'Surrey': ['Surrey MHA','Cloverdale MHA','Surrey Female HA','Semiahmoo MHA'],
    'Delta': ['Delta Female','North Delta MHA','South Delta MHA'],
    'Tri-Cities': ['Coquitlam MHA','Port Coquitlam MHA','Port Moody AHA','TRI Cities Female IHA','Tricity Hydra','Hydra'],
    'Maple Ridge and Pitt Meadows': ['Ridge Meadows MHA','Meadow Ridge Female MHA'],
    'Langley': ['Langley Girls IHA','Langley MHA','Aldergrove MHA'],
    'Abbotsford': ['Abbotsford Female HA','Abbotsford MHA'],
    'Chilliwack': ['Chilliwack MHA','Chilliwack MHA Female'],
    'Mission': ['Mission MHA'],
    'Hope': ['Hope & District'],
    'Sunshine Coast': ['Sunshine Coast MHA','Sunshine Coast MHA Female'],
    'Squamish': ['Squamish MHA'],
    'Whistler': ['Whistler MHA','Whistler MHA Female'],
    'Greater Victoria': ['Capital Region Female MHA'],
}
VALLEY = {'Abbotsford','Chilliwack','Mission','Hope','Langley'}


def town(name):
    return next((place for place, names in COMMUNITIES.items() if name in names), None)


def region(place):
    if place in VALLEY:
        return 'Fraser Valley'
    if place == 'Greater Victoria':
        return 'Vancouver Island'
    if place in ('Squamish','Whistler'):
        return 'Sea to Sky'
    if place == 'Sunshine Coast':
        return 'Coastal BC'
    return 'Greater Vancouver'


def locality(place):
    return '/hockey/' + slug(place) + '/'


def division(div):
    return '/division/' + div + '/'


def hubs(site):
    menu = []
    for place, names in sorted(COMMUNITIES.items()):
        members = [t for name in names for t in site.clubs.get(name, [])]
        if not members:
            continue
        path = locality(place)
        menu.append(f'<a href="{path}">{badge(members[0],40)}{e(place)} · {len(members)} teams</a>')
        games = {g['url']:g for t in members for g in site.by_team[t['id']]}
        clubs = [f'<a href="{club(site.clubs[n][0])}">{badge(site.clubs[n][0],38)}{e(n)}</a>'
                 for n in names if site.clubs.get(n)]
        body = '<div class="rr-clubs">'+''.join(clubs)+'</div>'+site.games(games.values(), 3)
        flights=sorted({entry for t in members for entry in site.groups[t['id']]})
        if flights:
            body+=panel('Local teams’ league tables',[a(*entry) for entry in flights])
        for cat, teams in groupby(sorted(members,key=lambda t:(t['c'],t['n'])),lambda t:t['c']):
            body += panel(cat,[site.team(t['id'])+' · '+a(division(t['divId']), 'Division')+
                               ' · '+str(t['w'])+' wins in '+str(t['lgp'])+' league games' for t in teams])
        site.emit(path,place+' minor hockey',
                  f'{region(place)}, British Columbia, Canada · Follow {len(members)} teams from {len(clubs)} local programs. Games include home and away fixtures.',
                  body,('/hockey/','Hockey communities'))
    site.emit('/hockey/','Minor hockey in British Columbia',
              'Find clubs, league scores and upcoming games in the Lower Mainland, Fraser Valley and other BC communities. Listings are not registration boundaries.',
              '<div class="rr-clubs">'+''.join(menu)+'</div>')
    divisions = []
    for div,fixtures in site.fixtures.items():
        title = div.upper()+' minor hockey'
        members = [t for t in site.teams.values() if t['divId']==div]
        divisions.append(a(division(div), title+f' · {len(members)} teams'))
        body = panel('Weekly coverage', site.reports[div][:3]+[a('/weekly/','All weekly reports')])
        body += site.games(fixtures, 4)
        body += panel('Flight standings',site.flights[div])
        for cat,teams in groupby(sorted(members,key=lambda t:(t['c'],t.get('rank') or 999,t['n'])),lambda t:t['c']):
            group = list(teams)
            leaders = [t for t in group if t.get('rank') and t['rg']=='pcaha'][:5]
            rows = [f"#{t['rank']} · {site.team(t['id'])}" for t in leaders]
            movers = sorted((t for t in group if (t.get('move') or 0)>0),key=lambda t:-t['move'])
            if movers:
                best = movers[0]
                rows.append(f"Climbing this month · {site.team(best['id'])} moved up {best['move']} places.")
            rows.append(a('/rankings/'+slug(cat)+'/', 'View '+cat+' rankings and teams'))
            body += panel(cat+' power rankings',rows)
        body += panel('Parent questions',[
            f'Which {div.upper()} scores count? These lists include regular league games. Placement and tournament results are separate.',
            'Where is my team? Choose its category above and check the full flight label on its schedule.',
            a('/guide/sportsmanship/','Which sportsmanship rules apply?')])
        site.emit(division(div), title+' in BC', f'{len(members)} teams in the {site.season} listings for British Columbia, Canada and visiting programs. Browse Pacific Coast Amateur Hockey Association (PCAHA) standings, forecasts and results by category.',body,('/division/','Age divisions'))
    site.emit('/division/','Minor hockey divisions in BC','Choose an age group for House, Rep and other listed programs.',
              panel('Age divisions',divisions))


def pair_url(div, pair):
    x,y=sorted(pair)
    return f'/head-to-head/{div}/{x}-{y}/'


def histories(site,div,games):
    pairs=defaultdict(list)
    for g in games:
        pairs[frozenset((g['h'],g['a']))].append(g)
    for pair,rows in pairs.items():
        if len(rows)<2:
            continue
        x,y=sorted(pair)
        path=pair_url(div,pair)
        for g in rows:
            g['history']=path
        one,two=site.teams[x],site.teams[y]
        finals=sorted((g for g in rows if 'hs' in g),key=lambda g:g['d'])
        goals=[(g['hs'],g['as']) if g['h']==x else (g['as'],g['hs']) for g in finals]
        wins=sum(l>r for l,r in goals)
        ties=sum(l==r for l,r in goals)
        desc=(f"{len(goals)} league meetings in {site.season}. {short(one)} won {wins}, {short(two)} won {len(goals)-wins-ties} and {ties} ended level."
              if finals else f"{len(rows)} league matchups listed this season. No final scores yet.")
        body=panel('Season comparison',[
            f"{site.team(t['id'])} · {t['w']}–{t['l']}–{t['t']} in league play · {t['gf']} scored, {t['ga']} allowed" for t in (one,two)])
        if goals:
            body+=panel('Scoring in this series',[
                f"{site.team(x)} scored {sum(l for l,r in goals)} and {site.team(y)} scored {sum(r for l,r in goals)}. "
                f"{sum(abs(l-r)<=1 for l,r in goals)} games finished tied or within one goal."])
        saved=[site.scorecard(g,f"Published home win {g['ph']:g}% · Tie {g['pt']:g}% · Away win {g['pa']:g}%") if g.get('src')=='p' else site.scorecard(g) for g in reversed(finals)]
        body+=site.games([g for g in rows if 'hs' not in g],None)
        if saved:
            body+=site.board('Earlier games and published picks',saved)
        site.emit(path, f"{div.upper()} · {short(one)} vs {short(two)} head to head", desc,body,(division(div),div.upper()+' hockey'))


def story(site, div, games, monday, sunday, fixtures):
    outcomes=defaultdict(Counter)
    surprises=[]
    for g in games:
        for side,other in [('h','a'),('a','h')]:
            diff=g[side+'s']-g[other+'s']
            stats=outcomes[g[side]]
            stats['W' if diff>0 else 'L' if diff<0 else 'T']+=1
            stats['gf']+=g[side+'s']
            stats['ga']+=g[other+'s']
            if diff>0 and g.get('src')=='p' and g['p'+side]<g['p'+other]:
                surprises.append((g['p'+side],g,side,other))
    best=max(outcomes,key=lambda tid:(outcomes[tid]['W'],-outcomes[tid]['L'],outcomes[tid]['T'],-tid))
    s=outcomes[best]
    lines=[]
    if s['W']:
        lines.append(f"Team spotlight · {site.team(best)} went {s['W']}–{s['L']}–{s['T']} in league play, scoring {s['gf']} and allowing {s['ga']}.")
    if surprises:
        p,g,w,l=min(surprises,key=lambda item:item[0])
        lines.append(f"{site.team(g[w])} beat {site.team(g[l])} {g[w+'s']}–{g[l+'s']} on {g['d']}. "
                     f"At {p:g}%, that was the lowest published win chance among this week’s underdog winners. "+a(g['url'],'Game recap'))
    total=sum(g['hs']+g['as'] for g in games)
    previous=[g for g in fixtures if 'hs' in g and str(monday-dt.timedelta(days=7))<=g['d']<str(monday)]
    changes=[]
    for tid in outcomes:
        history={day:rank for day,_,rank in site.teams[tid].get('hist',[])}
        start=history.get(str(monday-dt.timedelta(days=1)))
        end=history.get(min(str(sunday),site.today))
        if start and end and end<start:
            changes.append((start-end,tid,start,end))
    if changes:
        delta,tid,start,end=max(changes)
        lines.append(f"On the move · {site.team(tid)} climbed from #{start} to #{end} in the {e(site.teams[tid]['c'])} power rankings. These ratings are separate from league points.")
    if previous and site.today>str(sunday):
        prev=sum(g['hs']+g['as'] for g in previous)/len(previous)
        lines.append(f"Teams combined for {total/len(games):.1f} goals per game, compared with {prev:.1f} the week before.")
    else:
        lines.append(f"The {len(games)} recorded finals averaged {total/len(games):.1f} goals per game. "
                     f"{sum(g['hs']==g['as'] for g in games)} ended in a tie.")
    body=panel(div.upper()+' week in review',lines+[a(division(div),'Explore '+div.upper()+' standings and rankings')])
    if str(monday)<=site.today<=str(sunday):
        races=[]
        for path,label,left,right in site.close_flights[div]:
            races.append(f"{a(path,label)} · {site.team(left['id'])} has {left['pts']} points in {left['gp']} games and {site.team(right['id'])} has {right['pts']} in {right['gp']}.")
        if races:
            body+=panel('Close races for first',races[:3])
        picks=sorted((g for g in fixtures if 'hs' not in g and 'ph' in g and g['d']<=str(sunday)),
                     key=lambda g:abs(g['ph']-g['pa']))[:5]
        if picks:
            body+=site.board('Games to watch this week',map(site.scorecard,picks))
    return body


def articles(site):
    for i,(key,title,html) in enumerate(TOPICS):
        nxt=TOPICS[(i+1)%len(TOPICS)]
        site.emit('/guide/'+key+'/',title+' · BC minor hockey',
                  'A guide for PCAHA families in British Columbia, Canada. League examples use the 2026–27 rules.',
                  '<section class="panel card rr-read">'+html+'</section>'+panel('Read next',[a('/guide/'+nxt[0]+'/',nxt[1]),a('/guide/','All parent questions')]),
                  ('/guide/','Parent guide'),{'@type':'Article','headline':title,'author':{'@type':'Organization','name':'RinkRank','url':site.root+'/'}})
