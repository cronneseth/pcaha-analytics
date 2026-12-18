"""Static paths for league coverage. Only public team aggregates leave the build."""
import datetime as dt
import json
import re
from collections import defaultdict
from html import escape as e
from pathlib import Path

from guide import guide
from crests import badge, filename
from share import short, local_time

NAV = ('<a href="/hockey/">Communities</a> · <a href="/division/">Divisions</a> · <a href="/widgets/">Widgets</a> · '
       '<a href="/associations/">Associations</a> · <a href="/standings/">Flight standings</a> · '
       '<a href="/weekly/">Weekly reports</a> · <a href="/accuracy/">Accuracy</a> · '
       '<a href="/guide/">Parent guide</a> · <a href="/about/">About &amp; corrections</a>')


def slug(s):
    return re.sub('[^a-z0-9]+', '-', s.lower()).strip('-')


def a(path, label):
    return f'<a href="{e(path)}">{e(label)}</a>'


def structured(root, path, title, entity=None, crumbs=''):
    graph = []
    items = [('Home', '/')] + [(re.sub('<[^>]*>', '', label), url)
                               for url, label in re.findall(r'<a href="(/[^"]*)">(.*?)</a>', crumbs)]
    items.append((title, path))
    graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': name, 'item': root + url}
        for i, (name, url) in enumerate(items, 1)]})
    if entity:
        graph.append(dict(entity, url=root + path))
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False)
    return '<script type="application/ld+json">' + data.replace('<', r'\u003c') + '</script>'


def panel(title, lines):
    return '<section class="panel card"><h2>' + e(title) + '</h2>' + ''.join(
        '<p>' + line + '</p>' for line in lines) + '</section>'


def record(t):
    return f"{t['w']}–{t['l']}–{t['t']}"


def odds(g):
    bars = ''.join(f'<i style="flex:{g[k]}"></i>' for k in ('ph','pt','pa'))
    return f'<span class="rr-bars" aria-hidden="true">{bars}</span>' + f"Home win {g['ph']:g}% · Tie {g['pt']:g}% · Away win {g['pa']:g}%"


def accuracy(games):
    saved = [g for g in games if g.get('src') == 'p' and g['ph'] != g['pa'] and g['hs'] != g['as']]
    hits = sum((g['ph'] > g['pa']) == (g['hs'] > g['as']) for g in saved)
    return (f"RinkRank favoured the winner in <b>{hits} of {len(saved)} games ({hits/len(saved):.1%})</b>."
            if saved else 'No eligible published picks yet.')


def club(t):
    return '/association/' + slug(t['a']) + '/'


def team_entity(root, t):
    return {'@type': 'SportsTeam', 'sport': 'Ice hockey', 'name': t['n'],
            'logo': root + '/crests/' + filename(t),
            'memberOf': {'@type': 'SportsOrganization', 'name': t['a'], 'url': root + club(t)}}


class Discovery:
    def __init__(self, pub, root, index, urls, page):
        self.pub, self.root, self.urls, self.page = Path(pub), root, urls, page
        self.season = index['season']
        self.today = index['today']
        stamp = local_time(index.get('dataUpdated'))
        self.stamp = stamp.strftime('%B %-d, %Y at %-I:%M %p Pacific') if stamp else self.today
        self.clubs = defaultdict(list)
        self.flights = defaultdict(list)
        self.reports = defaultdict(list)
        self.finals = defaultdict(list)
        self.by_team = defaultdict(list)
        self.teams = {}
        self.links = {}
        self.groups = defaultdict(list)
        self.paths = set()
        self.close_flights = defaultdict(list)
        self.tables = {}
        self.fixtures = {}
        today = dt.date.fromisoformat(self.today)
        self.week_start = str(today - dt.timedelta(days=today.weekday()))
        self.watch = []
        self.meetings = defaultdict(list)
        self.races = []
        self.movers = []

    def emit(self, path, title, desc, body, parent=None, entity=None):
        if path in self.paths:
            raise ValueError('Duplicate page ' + path)
        self.paths.add(path)
        crumbs = (a(*parent) + ' › ' if parent else '') + e(title)
        html = (f'<section class="hero card"><div class="kicker">{e(self.season)} · RinkRank</div><h1>{e(title)}</h1>'
                f'<p class="lede">{e(desc)}</p></section>' + body +
                f'<p class="note">Season feed as of {e(self.stamp)} · '
                '<a href="https://games.pcaha.ca/standings">PCAHA standings</a> · '
                '<a href="/about/">Sources and forecast method</a></p>')
        self.page(self.pub / path.strip('/') / 'index.html', path, title + ' | RinkRank',
                  desc, html, crumbs, entity=entity)
        self.urls.append((path, 0.5))

    def team(self, ident):
        t = self.teams[ident]
        return f'<a href="{self.links[ident]}">{badge(t,29)}{e(short(t))}</a>'

    def scorecard(self, g, caption='', focus=None):
        final = 'hs' in g
        day = dt.date.fromisoformat(g['d']).strftime('%a · %b %-d')
        status = 'Team reported' if g.get('reported') else 'Final' if final else 'Awaiting score' if g.get('pending') else 'Preview'
        rows = []
        for side, score, other in [('h','hs','as'), ('a','as','hs')]:
            t = self.teams[g[side]]
            won = final and g[score] > g[other]
            value = str(g[score]) if final else ''
            label = f'<span>{e(short(t))}</span>'
            if focus is not None:
                label = f'<a href="{self.links[t["id"]]}">{label}</a>'
            rows.append(f'<span class="rr-row {"rr-win" if won else ""}">{badge(t,38)}'
                        f'{label}<b>{value}</b></span>')
        if not caption and not final and not g.get('pending'):
            caption = odds(g)
        detail = ''
        if not final:
            start = local_time(g.get('st'))
            clock = start.strftime('%-I:%M %p PT') if start else 'Time TBD'
            venue = 'Confirm rink with manager' if g['g']==1024234 else g.get('ar') or 'Rink TBD'
            detail = f'<span class="rr-venue">{clock} · {e(venue)}</span>'
        context = 'Home first'
        if focus is not None:
            home = focus == g['h']
            context = 'Home' if home else 'Away'
            if final:
                margin = (g['hs']-g['as']) * (1 if home else -1)
                context += ' · ' + ('Win' if margin>0 else 'Loss' if margin<0 else 'Tie')
        detail = f'<span class="rr-context">{context}</span>' + detail
        if focus is not None:
            return (f'<article class="rr-score"><small>{day}<a href="{g["url"]}">{status} ↗</a></small>'
                    + ''.join(rows) + detail + (f'<em>{caption}</em>' if caption else '') + '</article>')
        return (f'<a class="rr-score" data-clubs="{e(self.teams[g["h"]]["a"])} {e(self.teams[g["a"]]["a"])}" href="{g["url"]}"><small>{day}<span>{status} ↗</span></small>'
                + ''.join(rows) + detail + (f'<em>{caption}</em>' if caption else '') + '</a>')

    def board(self, title, cards):
        return f'<h2>{e(title)}</h2><div class="rr-scoregrid">' + ''.join(cards) + '</div>'


    def line(self, g):
        score = f" {g['hs']}–{g['as']} " if 'hs' in g else ' vs '
        return e(g['d']) + ' · ' + a(g['url'], g['home'] + score + g['away']) + (' · Awaiting final score' if g.get('pending') else '')

    def games(self, games, limit=5, focus=None):
        finals = sorted((g for g in games if 'hs' in g), key=lambda g:g['d'], reverse=True)
        pending = [g for g in games if g.get('pending')]
        future = sorted((g for g in games if 'hs' not in g and not g.get('pending')), key=lambda g:g['d'])
        groups = [('Latest league results', finals), ('Coming up', future)]
        if focus is not None:
            groups.reverse()
        return ''.join(self.board(label, (self.scorecard(g, focus=focus) for g in rows[:limit]))
                       for label, rows in [('Awaiting scores',pending)] + groups if rows)

    def division(self, div, D, teams, links):
        if self.links.keys() & links.keys():
            raise ValueError('Team IDs must be unique across divisions')
        from community import histories
        self.links.update(links)
        for t in teams.values():
            t['divId'] = div
            self.teams[t['id']] = t
            self.clubs[t['a']].append(t)
            if t.get('move') and t['move'] > 0 and t.get('rank'):
                self.movers.append((t['move'], t['id']))
        schedules = D['schedules']
        games = {}
        # Published IDs can be replaced by feed-generated IDs after the final.
        for g in D['upcoming']:
            if schedules.get(str(g['s']), {}).get('t') == 'League' and g['d'] >= self.today:
                games[g['g']] = dict(g)
        for g in D.get('awaiting', []):
            if schedules.get(str(g['s']), {}).get('t') == 'League':
                games[g['g']] = dict(g, pending=True)
        track = {g['g']: g for g in D['track']}
        for t in teams.values():
            for row in t['log']:
                if row['k'] != 'League' or not row['h']:
                    continue
                g = dict(track.get(row['g'], {}))
                g.update(reported=row.get('reported', False), g=row['g'], d=row['d'], h=t['id'], a=row['o'], s=row['s'],
                         hs=row['gf'], **{'as': row['ga']})
                games[g['g']] = g
        completed = {(g['d'],g['h'],g['a']) for g in games.values() if 'hs' in g}
        fixtures = []
        match_paths = set()
        for g in games.values():
            if g.get('pending') and (g['d'],g['h'],g['a']) in completed:
                continue
            if g['h'] not in links or g['a'] not in links:
                continue
            h, v = self.teams[g['h']], self.teams[g['a']]
            path = f"/game/{div}/{g['d']}-{g['h']}-{g['a']}/"
            if path in match_paths:
                path = path[:-1] + '-' + str(g['g']) + '/'
            match_paths.add(path)
            g.update(url=path, home=short(h), away=short(v))
            if g['g'] == 1024234:
                g['ar'] = ''
            if 'ph' in g and 'hs' not in g and g['d'] < str(dt.date.fromisoformat(self.today) + dt.timedelta(days=7)):
                self.watch.append(g)
            if 'hs' in g:
                self.meetings[frozenset((g['h'], g['a']))].append(g)
            fixtures.append(g)
            for tid in (g['h'], g['a']):
                self.by_team[tid].append(g)
            if 'hs' in g:
                self.finals[div].append(g)
        self.fixtures[div] = fixtures
        histories(self,div,fixtures)
        for g in fixtures:
            h, v = self.teams[g['h']], self.teams[g['a']]
            self.match(g, h, v, schedules.get(str(g['s']), {}).get('n', h['c']))
        for p in D['projections']:
            if p['kind'] != 'League':
                continue
            for group in p['groups']:
                rows = [r for r in group['rows'] if r['id'] in links]
                if not rows:
                    continue
                label = p['name'] if p['cat'].replace(' ','') not in p['name'].replace(' ','') else ''
                name = ' · '.join(filter(None, [p['cat'], label or re.sub(r'U\d+\s*[A-Z]+\b', '',p['name']).strip(), group['name']]))
                path = '/standings/' + slug(name) + '/'
                ids = {r['id'] for r in rows}
                for tid in ids:
                    self.tables.setdefault(tid,rows)
                    self.groups[tid].append((path, name))
                self.flights[div].append(a(path, name))
                rows.sort(key=lambda r: (r.get('rk') or 999, -r['pts'], -r['xPts']))
                if len(rows) >= 2 and rows[0]['gp'] and rows[0]['pts'] >= rows[1]['pts']:
                    gap = rows[0]['pts'] - rows[1]['pts']
                    if gap <= 2:
                        self.close_flights[div].append((path,name,rows[0],rows[1]))
                        self.races.append(a(path,name) + f" · {gap} points separate the first two teams.")
                trs = ''.join(f"<tr><td>{r.get('rk') or '–'}</td><td>{self.team(r['id'])}</td>"
                              f"<td>{r['gp']}</td><td>{r['pts']}</td><td>{r['sp'] if r.get('sp') is not None else '–'}</td>"
                              f"<td>{r['xPts']}</td></tr>" for r in rows)
                table = ('<div class="panel card"><table><thead><tr><th>#</th><th>Team</th><th>GP</th>'
                         '<th>Pts</th><th>SP</th><th>Projected pts</th></tr></thead><tbody>' + trs +
                         '</tbody></table><p>Points include sportsmanship points where awarded. '
                         'Projected totals are estimates. Official playoff qualification depends on league rules.</p></div>')
                matches = [g for g in fixtures if g['s'] == p['s'] and ids.intersection((g['h'], g['a']))]
                self.emit(path, name + ' standings', f"{len(rows)} teams · League points, sportsmanship, projections and fixtures.",
                          table + self.games(matches, None), ('/standings/', 'Flight standings'))
        self.weekly(div, fixtures)

    def match(self, g, h, v, league):
        title = f"{g['home']} vs {g['away']} · {g['d']}"
        final = 'hs' in g
        entity = None
        if final:
            desc = f"{league} · {'Team-reported' if g.get('reported') else 'Final'} score, home team first. {g['home']} {g['hs']}–{g['as']} {g['away']}."
            body = ''
            if 'src' in g:
                label = 'Published forecast' if g['src'] == 'p' else 'Historical estimate using earlier games'
                body += panel(label, [odds(g), a('/accuracy/', 'How we check predictions')])
        elif g.get('pending'):
            desc = f"{league} · Awaiting final score. The scheduled start has passed."
            body = panel('Awaiting final score', ['This page updates when the league feed reports a result.'])
        else:
            desc = f"{league} · {g.get('ar') or 'Venue to be confirmed'}. Game preview and estimated win chances."
            body = panel('Forecast', [odds(g), f"Expected goals, home {g['eh']:g} and away {g['ea']:g}."])
            if g.get('ar') and g.get('st'):
                venue, _, city = g['ar'].partition(' · ')
                entity = {'@type':'SportsEvent', 'sport':'Ice hockey', 'name':title,
                          'startDate':g['st'], 'homeTeam':team_entity(self.root, h),
                          'awayTeam':team_entity(self.root, v),
                          'location':{'@type':'Place', 'name':venue, 'address':city or g['ar']}}
                local = local_time(g['st'])
                body = f'<p>{local:%B %d, %Y · %I:%M %p} Pacific · Confirm with your team before travelling.</p>' + body
        centre = f"{g['hs']} – {g['as']}" if final else 'VS'
        body = (f'<div class="card rr-match"><a href="{self.links[h["id"]]}">{badge(h,86)}{e(short(h))}</a>'
                f'<b>{centre}</b><a href="{self.links[v["id"]]}">{badge(v,86)}{e(short(v))}</a></div>' + body)
        lines = []
        for t in (h,v):
            stat = f"{self.team(t['id'])} · {record(t)}"
            if t['lgp']:
                stat += f" · {t['gf']/t['lgp']:.1f} goals scored and {t['ga']/t['lgp']:.1f} allowed per league game"
            if not final and not g.get('pending'):
                recent = sorted((x for x in t['log'] if x['k']=='League'),key=lambda x:x['d'])[-5:]
                if recent:
                    stat += ' · Recent form, oldest first ' + ' '.join(x['r'] for x in recent)
            lines.append(stat)
        body += panel('Current league form', lines)
        if not final and not g.get('pending') and h['lgp'] and v['lgp']:
            attack, opponent = sorted([h,v],key=lambda t:t['gf']/t['lgp'],reverse=True)
            body += panel('Matchup to watch', [
                f"{self.team(attack['id'])} averages {attack['gf']/attack['lgp']:.1f} goals. "
                f"{self.team(opponent['id'])} has allowed {opponent['ga']/opponent['lgp']:.1f} per league game. "
                f"Watch whether {e(short(opponent))} can keep the score below that defensive average."])
        if final and 'src' in g and g['ph'] != g['pa']:
            fav = h if g['ph'] > g['pa'] else v
            result = ('played to a draw' if g['hs']==g['as'] else
                      'won' if (g['hs']>g['as'])==(fav==h) else 'lost')
            body += f"<p>{self.team(fav['id'])} had the higher win probability and {result}.</p>"
        body += panel('Current standings', [a(club(h),h['a'])+' · '+a(club(v),v['a']), a('/standings/', 'See league positions and remaining games')])
        prior = [x for x in self.meetings[frozenset((g['h'],g['a']))] if x['d'] < g['d']]
        if prior:
            body += self.board('Earlier league meetings',map(self.scorecard, sorted(prior,key=lambda x:x['d'],reverse=True)))
        if not final and not g.get('pending'):
            body += panel('Detailed scouting', [a(f"/#{team['divId']}-game-{g['g']}-{team['id']}",short(team)+' game plan') for team in (h,v)])
        if g.get('history'):
            body = '<p class="lede">'+a(g['history'],'Head-to-head history and upcoming meetings →')+'</p>'+body
        self.emit(g['url'], title, desc, body, ('/standings/','League standings'), entity)

    def weekly(self, div, fixtures):
        weeks = defaultdict(list)
        for g in fixtures:
            if 'hs' in g:
                d = dt.date.fromisoformat(g['d'])
                weeks[d - dt.timedelta(days=d.weekday())].append(g)
        for monday, games in sorted(weeks.items(), reverse=True):
            sunday = monday + dt.timedelta(days=6)
            title = f"{div.upper()} hockey · Week of {monday:%B %-d, %Y}"
            path = f'/weekly/{div}/{monday}/'
            self.reports[div].append(a(path, title))
            goals = sum(g['hs']+g['as'] for g in games)
            close = sum(abs(g['hs']-g['as'])<=1 for g in games)
            desc = f"{len(games)} league finals, {goals} goals. {close} games ended tied or separated by a single goal."
            upsets = []
            for g in games:
                if g.get('src')=='p' and g['hs']!=g['as']:
                    win, lose = (g['ph'],g['pa']) if g['hs']>g['as'] else (g['pa'],g['ph'])
                    if win < lose:
                        upsets.append((win,g))
            body = '<div class="rr-statline">' + ''.join(
                f'<div><b>{number}</b>{label}</div>' for number,label in
                [(len(games),'League finals'),(goals,'Goals'),(close,'Ties or one-goal games')]) + '</div>'
            from community import story
            body += story(self,div,games,monday,sunday,fixtures)
            body += panel('Published picks', [accuracy(games), a('/accuracy/', 'What counts toward accuracy?')])
            if upsets:
                body += self.board('Surprise wins', [self.scorecard(g, f'Winner had a {pct:g}% chance') for pct,g in sorted(upsets,key=lambda x:x[0])[:3]])
            future = [g for g in fixtures if 'hs' not in g and str(monday)<=g['d']<=str(sunday)]
            body += '''<div class="rr-filter" hidden>
<label for="rr-search">Find a team in this week’s games</label>
<input type="search" id="rr-search" placeholder="Team name or club" autocomplete="off">
<small role="status" id="rr-count"></small></div>'''
            body += '<div id="rr-fixtures">' + self.games(games + future, None) + '</div>'
            body += '<script defer src="/score-filter.js"></script>'
            self.emit(path,title,desc,body,('/weekly/','Weekly reports'),
                      {'@type':'Article','headline':title,'description':desc,
                       'author':{'@type':'Organization','name':'RinkRank','url':self.root+'/'}})

    def intro(self,t):
        tid = t['id']
        lines = [f"{e(t['n'])} plays in {e(t['c'])}. The league record is {record(t)} (wins, losses, ties)."]
        log = sorted((x for x in t['log'] if x['k']=='League'),key=lambda x:x['d'])[-5:]
        if log:
            lines.append(f"In the last {len(log)} league games, the team scored {sum(x['gf'] for x in log)} goals and allowed {sum(x['ga'] for x in log)}.")
        for game in self.by_team[tid]:
            if game.get('pending'):
                lines.append(self.line(game))
        lines.append(' · '.join([a(club(t),t['a'])]+[a(url,label) for url,label in self.groups[tid]]))
        games = self.by_team[tid]
        upcoming = sorted((g for g in games if 'hs' not in g and not g.get('pending')),key=lambda x:x['d'])
        if upcoming:
            g = upcoming[0]
            lines.append(a(g['url'],f"Next league game · {g['home']} vs {g['away']} on {g['d']}"))
        from community import town,locality,division
        place=town(t['a'])
        links=[a(division(t['divId']),t['divId'].upper()+' hockey'),a('/widgets/#'+str(tid),'Embed this team')]
        if place:
            links.append(a(locality(place),place+' hockey'))
        lines.append(' · '.join(links))
        histories={g['history']:g for g in games if g.get('history')}
        if histories:
            lines.append('Head to head · '+' · '.join(a(url,g['away'] if g['h']==tid else g['home']) for url,g in histories.items()))
        return panel('Season overview',lines)

    def finish(self):
        from community import hubs, articles, town, locality
        from widgets import publish
        hubs(self)
        articles(self)
        publish(self)
        directory = []
        for name, members in sorted(self.clubs.items(), key=lambda pair:pair[0].lower()):
            path = club(members[0])
            directory.append(f'<a href="{path}">{badge(members[0],48)}{e(name)}</a>')
            lines, streaks, matches = [], [], {}
            for t in sorted(members,key=lambda t:(t['c'],t['n'])):
                tid = t['id']
                lines.append(f"{self.team(tid)} · {e(t['c'])} · {record(t)} · "+a(self.links[tid]+'#monday','Monday email'))
                matches.update({g['url']:g for g in self.by_team[tid]})
                count = 0
                for x in sorted(t['log'], key=lambda x:x['d'],reverse=True):
                    if x['k'] != 'League':
                        continue
                    if x['r']!='W':
                        break
                    count += 1
                if count >= 2:
                    streaks.append(f"{self.team(tid)} · {count} league wins in a row")
            place=town(name)
            body = (f'<p>{a(locality(place),place+" hockey")} · British Columbia, Canada</p>' if place else '') + badge(members[0],64) + panel('Teams and league records',lines)
            if streaks:
                body += panel('Winning streaks',streaks)
            towns = sorted({g['ar'].split(' · ')[-1] for g in matches.values()
                            if g['h'] in {t['id'] for t in members} and ' · ' in (g.get('ar') or '')})
            if towns:
                body += panel('Upcoming home rink locations', [e(', '.join(towns))])
            body += self.games(matches.values())
            self.emit(path,name+' hockey',f"{len(members)} listed teams · Standings, league scores and schedules.",
                      body,('/associations/','Associations'),{'@type':'SportsOrganization','name':name,'sport':'Ice hockey'})
        self.emit('/associations/','Minor hockey associations','Find your club and follow its teams across age groups.',
                  '<div class="rr-clubs">'+''.join(directory)+'</div>')
        for path,title,desc,groups in [
                ('/standings/','PCAHA flight and league standings','Compare points, sportsmanship and projected finishes by division.',self.flights),
                ('/weekly/','RinkRank Weekly','League results, upsets and published picks. The current week updates as scores arrive.',self.reports)]:
            lead = ''
            if path == '/weekly/' and self.watch:
                picks = sorted(self.watch,key=lambda g:abs(g['ph']-g['pa']))[:5]
                lead = self.board('Close matchups in the next seven days', map(self.scorecard,picks))
            if self.movers and path == '/weekly/':
                lead += panel('Climbing the power rankings this month', [
                    self.team(tid) + f" · Up {change} places to #{self.teams[tid]['rank']} in {e(self.teams[tid]['c'])}"
                    for change,tid in sorted(self.movers,reverse=True)[:5]])
            if self.races and path == '/standings/':
                lead = panel('Tight races for first', self.races[:5])
            self.emit(path,title,desc,lead + ''.join(panel(k.upper(),v) for k,v in groups.items()))
        body = panel('All divisions',[accuracy(sum(self.finals.values(),[]))])
        body += panel('By division',[div.upper()+' · '+accuracy(games) for div,games in self.finals.items()])
        body += panel('Which games count?',[
            'We compare the published home and away win chances with the league final. Tied games, equal win chances, missing picks and reconstructed predictions are excluded. This measures winner selection, not exact scores or probability calibration.',
            'Past performance does not guarantee a future result. Early-season forecasts have fewer results to draw on.'])
        ev = json.loads(Path(__file__).with_name('evaluation-3-seasons.json').read_text())
        body += panel('Historical model tests',[
            f"{e(row['season'])} · {row['games']:,} games in the historical evaluation." for row in ev['seasons']] +
            ['These are retrospective tests using earlier games to predict later weeks. They are separate from the published league picks above.'])
        self.emit('/accuracy/','RinkRank prediction accuracy','How often did the team we favoured win? Only published league forecasts count here.',body)
        self.emit('/about/','About RinkRank','Independent minor hockey scores and forecasts for families in British Columbia.',
                  panel('Sources and corrections',[
                      'RinkRank uses public PCAHA schedules, standings and final scores. Automated updates can lag behind corrections. Check the feed time on each page.',
                      'For a missing or disputed score, compare the game with <a href="https://games.pcaha.ca/">PCAHA</a> and ask your association to correct the official record.']) +
                  panel('How power rankings work',[
                      'The model estimates attacking and defensive strength from scores, opponents and home advantage. It caps goals at nine per side when fitting ratings to limit the effect of blowouts. Published scores are unchanged.',
                      'We model possible goal totals for each team and turn those into win, tie and loss chances. Standings projections simulate remaining games and include uncertainty in team strength.',
                      'A power ranking estimates team strength. League position reflects points already earned. The two can differ.',
                      a('/accuracy/','Check our published picks')]))
        self.emit('/guide/','BC minor hockey parent guide',
                  'Find your team, make sense of the standings and get ready for your next game.', guide())
        (self.pub/'llms.txt').write_text('# RinkRank\n\n> Independent BC minor hockey coverage. Forecasts are estimates.\n\n## Directories\n' +
            ''.join(f'- [{label}]({self.root}/{path}/)\n' for path,label in [
                ('hockey','BC communities'),('division','Age divisions'),('teams','Teams'),('associations','Clubs'),('standings','League standings'),('weekly','Weekly reports'),
                ('accuracy','Published prediction accuracy'),('guide','Parent guide'),('about','Sources and methods')]))
