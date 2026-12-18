"""Plain HTML pages that search engines can read, built on Netlify after share.py.

The site itself is one page with '#' links, which Google can't index team by team.
This writes a real page for every team and every category's rankings, plus a team
directory, sitemap.xml and robots.txt, so a parent who searches for their team's
standings or schedule lands on RinkRank.

  /teams/                          every team, by age group and category
  /rankings/<div>-<cat>/           a category's power rankings
  /team/<div>-<team>/              one team: record, flight standings, results, schedule

Usage: python seo.py <public dir>
"""
import datetime as dt
import html
import json
import os
import re
import sys
from urllib.parse import urlencode

from insights import briefing, sections
from discovery import Discovery, NAV, structured, team_entity
from weekly_email import write_preview
from crests import badge
from share import BRAND, chance_word, flight_place, local_time, next_game, ordinal, ranks, short

e = html.escape
URL = (os.environ.get('SITE_URL') or os.environ.get('URL') or 'https://rinkrank.net').rstrip('/')


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


CSS = """
.crumbs,.note,.facts span{color:var(--muted);font-size:14px}
.crumbs{margin:0 0 16px}.lede{line-height:1.55;margin:12px 0 17px}
.hero .lede a{color:white;text-decoration:underline}
.hero .pill{background:#ffffff16;border:1px solid #ffffff70;color:white}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px}
.facts b{display:block;font-size:26px;letter-spacing:-1px}.facts .card{margin:0;padding:16px}
h2{margin:24px 0 8px}.note{margin:7px 0 12px}
.panel{overflow-x:auto;padding:10px 16px}.panel+ .panel{margin-top:14px}
th,td{text-align:left;vertical-align:middle}th.n,td.n{text-align:right;white-space:nowrap}
td:not(.n){overflow-wrap:anywhere}.cols{columns:3 235px;padding-left:19px;line-height:2}
.headerLinks{display:flex;gap:17px}.headerLinks a{font-weight:700;color:#d0e3ff}
main{max-width:990px}footer{padding:16px 18px 42px}
@media(max-width:600px){.hide-sm{display:none}.facts{grid-template-columns:1fr 1fr;gap:8px}.facts .card,.panel{padding:10px}.headerLinks{gap:12px;font-size:13px}.facts span,td .note{font-size:12px}.hero .tools a{justify-content:center;width:100%}.panel td{padding:10px 3px}}
"""


def page(path, canonical, title, desc, body, crumbs='', image='/og/home.png?v=crest1', entity=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{URL}{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{URL}{canonical}"><meta property="og:image" content="{URL}{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon-192.png?v=crest1"><link rel="manifest" href="/manifest.webmanifest?v=crest1">
<link rel="stylesheet" href="/v2/family.css"><link rel="stylesheet" href="/v2/league.css?v=mail1">
{structured(URL, canonical, title, entity, crumbs)}<link rel="stylesheet" href="/directory.css"><link rel="stylesheet" href="/scoreboard.css"><script defer src="/traffic.js"></script></head><body>
<header><div class="bar"><a class="brand" href="/"><img src="/v2/rink.svg?v=crest1" width="36" height="36" alt="">Rink<span>Rank</span></a>
<div class="headerLinks"><a href="/teams/">Teams</a><a href="/#scores">Scores</a><a href="/#search">Search</a></div></div></header><main>
{f'<p class="crumbs">{crumbs}</p>' if crumbs else ''}
{body}</main>
<footer>{NAV}<br>Club logos belong to their respective owners. {BRAND} is an independent site, not affiliated with PCAHA, BC Hockey or Spordle. Ratings and previews are estimates for fun, not for betting.
<br><a href="/teams/">All teams</a> · <a href="/">Open {BRAND}</a></footer></body></html>"""
    with open(path, 'w') as f:
        f.write(doc.replace('<img alt="" width=', '<img loading="lazy" alt="" width='))


def nice_date(d):
    return dt.date.fromisoformat(d).strftime('%a %b %-d')


TEAM_STYLE = """
.rrhead h1{font-size:clamp(25px,4.5vw,42px);line-height:1.1;margin:8px 0 16px;overflow-wrap:anywhere}
.rrhead .tools{flex-wrap:wrap}.rrhead .action{color:#0c3058;background:#9ef4da}
.rrhead .rrlast{font-size:17px;margin:10px 0 16px}.rrhead .rrlast b{color:white;font-size:20px}
.rrmail,.rrpair{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:center}
.rrmail{border:1px solid #a9c6f6;border-top:4px solid #1554cf;scroll-margin-top:18px}
.rrmail h2,.rrpair h2{margin:5px 0 8px;font-size:23px;line-height:1.17}
.rrmail p,.rrpair p{margin:7px 0}.rrmail .kicker,.rrpair .kicker{color:#104ec8}
.rrmail .rrshare{margin-top:9px;display:flex;width:100%;align-items:center;justify-content:center;gap:8px;background:#08634c;color:white;min-height:46px;border-radius:10px;padding:10px;text-align:center;font-size:14px;white-space:normal;line-height:1.3}
.rrmail a.mail-preview{display:block;text-align:center;background:var(--pale);border-radius:10px;padding:10px;font-size:15px;text-decoration:none}
.rrmail details div{background:var(--pale);padding:12px;border-radius:10px;font-size:14px}
.rrmail input,.rrmail button{width:100%;display:block;margin:6px 0}.rrmail label{font-weight:650;font-size:14px}
.rrmail .note{font-size:13px}.rrmail [role=status]{color:#10458d;font-weight:650}
.rrpair{align-items:stretch;margin:16px 0;gap:14px}.rrpair>.card{margin:0;min-width:0;overflow-wrap:anywhere}
.rrpair>.card:last-child:nth-child(odd){grid-column:1/-1}.rrpair .form{margin:12px 0}.rrpair .form i{width:30px;height:30px}
.rrprob{display:flex;gap:3px;margin:14px 0 6px}.rrprob span{height:8px;border-radius:4px}
.rrlabels{display:flex;justify-content:space-between;font-size:13px;font-weight:700;margin-bottom:14px}
.rrmail button:disabled{opacity:.6}.rrpair a{display:inline-block;padding:5px 0}
@media(max-width:720px){.rrmail,.rrpair{grid-template-columns:1fr;gap:12px}.rrmail,.rrhead,.rrpair>.card{padding:16px}.rrhead .tools{gap:7px}.rrmail h2,.rrpair h2{font-size:21px}.rrmail input{font-size:16px}.rrhead .rrlast{font-size:15px}}
"""
MAIL_JS = """<script>
const signup=document.getElementById('rrsignup');
signup.addEventListener('submit',async event=>{
 event.preventDefault();
 const f=signup, btn=f.querySelector('button'), msg=f.querySelector('[role=status]');
 if(btn.disabled)return;
 btn.disabled=true;msg.textContent='Sending confirmation…';
 try{
  const res=await fetch('/api/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:f.elements.email.value.trim(),team:f.dataset.team,name:f.dataset.name,website:f.elements.website.value})});
  const data=await res.json();
  if(!res.ok||!data.ok){msg.textContent=data.error||'Please check the address and try again.';btn.disabled=false;return}
  window.rrCount?.('signup');
  f.querySelector('.rrfields').hidden=true;
  msg.textContent='Check your inbox for RinkRank. Tap the confirmation link to start your Monday email.';
  try{localStorage.setItem('rr-mail-'+f.dataset.team,'1')}catch{}
 }catch{msg.textContent='Could not reach RinkRank. Please try again.';btn.disabled=false}
});
</script>"""


def team_intro(t, D, div, season, fp, g, up, key, today, path):
    nm = e(short(t))
    ident = t['id']
    base = f"/#{div['id']}"
    games = sorted((x for x in t['log'] if x['k']=='League'),key=lambda x:x['d'])
    def opp(x):
        other = D['teams'].get(str(x['o']))
        return e(short(other)) if other else 'Opponent'
    def score(x):
        return f"{nice_date(x['d'])} · <b>{x['r']} {x['gf']}–{x['ga']}</b> {'vs' if x['h'] else 'at'} {opp(x)}"
    latest = 'Latest final · '+score(games[-1]) if games else 'Follow the season from the opening faceoff.'
    place = f'{ordinal(fp[0])} in {e(fp[2])} · {fp[3]} pts' if fp else 'League record'
    record = f"{t['w']}–{t['l']}–{t['t']}"
    hero = f"""<style>{TEAM_STYLE}</style><section class="card hero rrhead">
    <div class="kicker">{e(t['c'])} · {e(season)} · {record} W-L-T</div>
    <h1>{badge(t,55)}{e(t['n'])}</h1><p class="rrlast">{latest}</p>
    <div class="tools"><a class="action" href="#monday">Get the free Monday email ↓</a>
    <a class="pill" href="/#{key}">Follow team →</a>
    <a class="pill" href="{base}-weekly-{ident}">Weekly outlook</a></div></section>"""
    sample=f'<a class="mail-preview" href="/email-preview/{div["id"]}-{ident}.html">Preview Monday email ↗</a>'
    message = (f"Follow {t['n']} on RinkRank! Check our scores, standings and upcoming games, "
               f"and sign up for the free Monday team email. {URL}{path}")
    whatsapp = 'https://api.whatsapp.com/send/?' + urlencode(dict(text=message, type='custom_url', app_absent=0))
    mail=f"""<section class="card rrmail" id="monday"><div><div class="kicker">Free every Monday morning</div>
    <h2>Follow {nm} by email</h2><p>Get weekend scores, league leaders and team insights, plus a scouting report for the next opponent.</p>
    <a class="wa rrshare" target="_blank" rel="noopener noreferrer" href="{e(whatsapp)}">
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2"/></svg>
    Share with your team on WhatsApp</a></div>
    <div><form id="rrsignup" method="post" action="/api/subscribe" data-team="{div['id']}:{ident}" data-name="{nm}">
    <div class="rrfields"><label for="rraddress">Email address</label><input id="rraddress" name="email" type="email" required autocomplete="email" placeholder="you@example.com">
    <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none">
    <button class="action" type="submit">Send me the Monday email →</button>
    <p class="note">Confirm by email. One update a week for this team. Unsubscribe in one tap. <a href="/privacy/">Privacy</a></p></div>
    <p role="status" aria-live="polite"></p></form>{sample}</div></section>{MAIL_JS}"""
    cards=[]
    if g:
        other=e(short(g['o'])) if g['o'] else 'Opponent to be confirmed'
        lt=local_time(g['st'])
        when=nice_date(g['d'])+(lt.strftime(' · %-I:%M %p') if lt else '')
        rink='Confirm the rink with your manager. The league and team schedules disagree.' if up and up['g']==1024234 else g['ar'] or 'Rink to be confirmed'
        forecast=''
        if up:
            mine,away=(up['ph'],up['pa']) if g['home'] else (up['pa'],up['ph'])
            odds=[mine,up['pt'],away]
            bars=''.join(f'<span style="flex:{v};background:{c}"></span>' for v,c in zip(odds,['#1554cf','#ccd7ea','#09806a']))
            forecast=f"""<div class="rrprob" aria-hidden="true">{bars}</div><div class="rrlabels"><span>Win {mine:g}%</span><span>Tie {up['pt']:g}%</span><span>Loss {away:g}%</span></div>
            <a href="{base}-game-{up['g']}-{ident}">Read the matchup preview →</a>"""
        cards.append(f"""<div class="card"><div class="kicker">Next game · {when}</div><h2>{badge(g["o"],32)}{'Home vs' if g['home'] else 'Away at'} {other}</h2>
        <p class="note">{e(rink)}</p>{forecast}</div>""")
    if games:
        last=games[-5:]
        trail=''.join(f'<i class="{x["r"]}">{x["r"]}</i>' for x in last)
        w,l,ties=[sum(x['r']==s for x in last) for s in 'WLT']
        gf,ga=[sum(x[k] for x in last) for k in ('gf','ga')]
        cards.append(f"""<div class="card"><div class="kicker">Recent form · Newest on right</div>
        <h2>{w}–{l}–{ties} over {len(last)} {'game' if len(last)==1 else 'games'}</h2><div class="form">{trail}</div>
        <p>{gf} goals scored · {ga} allowed</p><a href="{base}-profile-{ident}">Explore team history →</a></div>""")
    for title, text in sections(t['brief']):
        cards.append(f'<section class="card"><div class="kicker">{title}</div><p>{text}</p></section>')
    return hero+mail+('<div class="rrpair">'+''.join(cards)+'</div>' if cards else '')


def main():
    pub = sys.argv[1]
    index = json.load(open(os.path.join(pub, 'data', 'index.json')))
    today = index.get('today') or dt.date.today().isoformat()
    updated = dt.date.fromisoformat(today).strftime('%B %-d, %Y')
    season = index.get('season') or ''
    urls, directory = [('/', 1.0), ('/teams/', 0.8)], []
    with open(os.path.join(pub, 'directory.css'), 'w') as f:
        f.write(CSS + '.panel h2:first-child{margin-top:6px}.panel p{line-height:1.55}main{overflow-wrap:anywhere}')
    discover = Discovery(pub, URL, index, urls, page)
    n_team = n_cat = 0
    for div in index['divisions']:
        D = json.load(open(os.path.join(pub, 'data', f"{div['id']}.json")))
        for team in D['teams'].values():
            if team['rg'] != 'visitor':
                team['brief'] = briefing(D,team,today)
        with open(os.path.join(pub, 'data', div['id']+'.json'), 'w') as target:
            json.dump(D,target,separators=(',',':'))
        rk = ranks(D)
        teams = {k: t for k, t in D['teams'].items() if t['rg'] != 'visitor'}
        # One clean address per team, unique within the age group.
        seen, link = {}, {}
        for t in sorted(teams.values(), key=lambda t: t['id']):
            s = slug(short(t))
            s = s if s not in seen else f"{s}-{t['id']}"
            seen[s] = 1
            link[t['id']] = f"/team/{div['id']}-{s}/"
        discover.division(div['id'], D, teams, link)
        cats_out = []
        for c in D['cats']:
            members = [teams[str(i)] for i in c['teams'] if str(i) in teams]
            if not members:
                continue
            cat_url = f"/rankings/{slug(c['c'])}/"
            cats_out.append((c['c'], cat_url, members))
            for t in members:
                t['_cat_url'] = cat_url

        def tlink(tid, text=None):
            o = D['teams'].get(str(tid))
            if not o:
                return 'TBD'
            label = badge(o)+e(text or short(o))
            return f'<a href="{link[o["id"]]}">{label}</a>' if o['id'] in link else label

        # ---- category rankings pages ----
        for cname, cat_url, members in cats_out:
            regions = [rg for rg in ('pcaha', 'island') if any(t['rg'] == rg for t in members)]
            body = [f'<h1>{e(cname)} power rankings</h1>',
                    f'<p class="lede">Every {e(cname)} team ranked by RinkRank\'s power rating, which weighs every score against the strength of the opponent. Updated {updated}.</p>',
                    f'<a class="action" href="/#{div["id"]}-rankings">Open the live rankings</a>']
            for rg in regions:
                lst = sorted([t for t in members if t['rg'] == rg], key=lambda t: -t['net'])
                if len(regions) > 1:
                    body.append(f'<h2>{"PCAHA" if rg == "pcaha" else "Vancouver Island"}</h2>')
                rows = ''.join(f'<tr><td class="n">{i + 1}</td><td>{tlink(t["id"], t["n"])}</td><td class="hide-sm">{e(t.get("grp") or "")}</td>'
                               f'<td class="n">{t["w"]}-{t["l"]}-{t["t"]}</td></tr>' for i, t in enumerate(lst))
                body.append(f'<div class="panel card"><table><thead><tr><th class="n">#</th><th>Team</th><th class="hide-sm">Flight</th><th class="n">W-L-T</th></tr></thead><tbody>{rows}</tbody></table></div>')
            page(os.path.join(pub, cat_url.strip('/'), 'index.html'), cat_url,
                 f'{cname} Power Rankings {season} | {BRAND}'.replace('  ', ' '),
                 f'Every {cname} minor hockey team in PCAHA ranked, with records and flights. Updated {updated}.',
                 '\n'.join(body), f'<a href="/teams/">All teams</a> › {e(cname)}')
            urls.append((cat_url, 0.7))
            n_cat += 1

        # The public search pages cover league fixtures only.
        league_view = dict(D, upcoming=[x for x in D['upcoming']
                              if D['schedules'].get(str(x['s']),{}).get('t')=='League'
                              and x['d'] >= today])
        # ---- team pages ----
        for t in teams.values():
            r, fp, g = rk.get(t['id']), flight_place(D, t), next_game(league_view, dict(t, fut=[]))
            if fp:
                published = next((r for p in D['projections'] if p['kind']=='League' for group in p['groups'] for r in group['rows'] if r['id']==t['id']), None)
                if published and published.get('rk'):
                    fp = (published['rk'], *fp[1:])
            nm, full = short(t), t['n']
            key = f"{div['id']}-team-{t['id']}"
            up = next((x for x in league_view['upcoming'] if t['id'] in (x['h'], x['a'])), None)
            write_preview(pub,D,div['id'],t,today)
            body = [team_intro(t,D,div,season,fp,g,up,key,today,link[t["id"]]),
                    '<div class="facts">'
                    f'<div class="card"><b>{t["w"]}-{t["l"]}-{t["t"]}</b><span>League record (W-L-T)</span></div>'
                    + (f'<div class="card"><b>{ordinal(fp[0])}</b><span>of {fp[1]} in {e(fp[2])}</span></div>' if fp else '')
                    + (f'<div class="card"><b>#{r[0]}</b><span>of {r[1]} in {e(t["c"])}</span></div>' if r else '')
                    + f'<div class="card"><b>{t["gf"]}-{t["ga"]}</b><span>Goals for and against</span></div></div>']
            opponent = D['teams'][str(up['a'] if t['id']==up['h'] else up['h'])] if up else {}
            payload = json.dumps(dict(team=t.get('leaders'),opponent=opponent.get('leaders'),
                                      label=opponent.get('n','')),separators=(',',':'))
            body.append(f'<div id="league-stats" data-stats="{e(payload)}"></div><script src="/v2/league.js?v=mail1"></script>')
            # flight standings
            for p in D['projections']:
                if p['kind'] != 'League':
                    continue
                grp = next((gg for gg in p['groups'] if any(x['id'] == t['id'] for x in gg['rows'])), None)
                if not grp:
                    continue
                started = any(x['gp'] > 0 for x in grp['rows'])
                rows = sorted(grp['rows'], key=lambda x: (x.get('rk') or 999, -x['pts'], -x['xPts']) if started else (-x['top'], -x['xPts']))
                trs = ''.join(f'<tr class="{"me" if x["id"] == t["id"] else ""}"><td class="n">{(x.get("rk") or i + 1) if started else ""}</td><td>{tlink(x["id"])}</td>'
                              f'<td class="n">{x["gp"]}</td><td class="n">{x["pts"]}</td><td class="n">{x.get("sp") if x.get("sp") is not None else "–"}</td><td class="n">{round(x["top"])}%</td></tr>' for i, x in enumerate(rows))
                body.append(f'<h2>{e(grp.get("name") or p["name"])} standings</h2><p class="note">{e(p["name"])}'
                            f'{"" if started else ". League play hasn&#39;t started, so teams are listed by their chance of a top-half finish"}.</p>'
                            f'<div class="panel card"><p class="note">Sportsmanship points (SP) are included in points where awarded.</p><table><thead><tr><th class="n">#</th><th>Team</th><th class="n">GP</th><th class="n">Pts</th><th class="n">SP</th><th class="n">Top half</th></tr></thead><tbody>{trs}</tbody></table></div>')
                break
            # schedule
            matches = {g['g']:g['url'] for g in discover.by_team[t['id']]}
            fut = [f for f in t.get('fut', []) if f[6] in matches]
            if fut:
                trs = []
                for f in fut[:12]:
                    lt = local_time(f[5])
                    venue = 'Confirm rink with manager' if any(x['g']==1024234 and x['st']==f[5] and {x['h'],x['a']}=={t['id'],f[1]} for x in D['upcoming']) else f[3]
                    trs.append(f'<tr><td>{nice_date(f[0])}{"<br><span class=note>" + lt.strftime("%-I:%M %p") + "</span>" if lt else ""}</td>'
                               f'<td>{"vs" if f[2] else "@"} {tlink(f[1])}<br><span class="note">{e(venue or "")}</span></td>'
                               f'<td class="hide-sm"><a href="{matches[f[6]]}">{e(chance_word(f[4]))} · Preview</a></td></tr>')
                body.append(f'<h2>Upcoming games</h2><div class="panel card"><table><thead><tr><th>Date</th><th>Opponent and rink</th><th class="hide-sm">Going in</th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
            # results
            league_log = [x for x in t['log'] if x['k']=='League']
            def recap(x):
                score = f'{x["gf"]}-{x["ga"]}'
                return f'<a href="{matches[x["g"]]}">{score}</a>' if x['g'] in matches else score
            if league_log:
                trs = ''.join(f'<tr><td>{nice_date(x["d"])}</td><td>{"vs" if x["h"] else "@"} {tlink(x["o"])}</td>'
                              f'<td class="n"><span class="{x["r"]}">{x["r"]}</span> {recap(x)}</td></tr>' for x in reversed(league_log))
                body.append(f'<h2>League results</h2><div class="panel card"><table><thead><tr><th>Date</th><th>Opponent</th><th class="n">Score</th></tr></thead><tbody>{trs}</tbody></table></div>')
            body.append(f'<p class="note">Feed updated {e(discover.stamp)}. <a href="#monday">Get the free Monday email ↑</a> · '
                        f'<a href="{t["_cat_url"] if "_cat_url" in t else "/teams/"}">See every {e(t["c"])} team ranked</a>.</p>')
            desc = (f"{full}: {t['w']}-{t['l']}-{t['t']}"
                    + (f", {ordinal(fp[0])} in {fp[2]}" if fp else '') + '. '
                    + (f"Next game {nice_date(g['d'])} vs {short(g['o']) if g['o'] else 'TBD'}. " if g else '')
                    + 'Standings, schedule, scores and game previews.')
            body.insert(1, discover.intro(t))
            page(os.path.join(pub, link[t['id']].strip('/'), 'index.html'), link[t['id']],
                 f'{nm} ({t["c"]}) standings, schedule and scores | {BRAND}', desc, '\n'.join(body),
                 f'<a href="/teams/">All teams</a> › <a href="{t.get("_cat_url", "/teams/")}">{e(t["c"])}</a> › {e(nm)}', image=f'/og/{key}.png?v=crest1-{today}', entity=team_entity(URL, t))
            urls.append((link[t['id']], 0.6))
            n_team += 1
        directory.append((div['name'], [(cname, cat_url, sorted(members, key=lambda t: short(t))) for cname, cat_url, members in cats_out], link))

    discover.finish()
    # IndexNow verifies the host with a plain text file at the site root.
    key = os.getenv('RR_INDEXNOW_KEY')
    if key and re.fullmatch('[a-zA-Z0-9-]{8,128}', key):
        with open(os.path.join(pub, key + '.txt'), 'w') as key_file:
            key_file.write(key)
    if len(urls) != len(set(path for path,_ in urls)):
        raise ValueError('Duplicate sitemap URL')
    # ---- team directory ----
    body = ['<h1>Every PCAHA team</h1>',
            f'<p class="lede">Find your team for standings, schedule, scores and game previews. Updated {updated}.</p>']
    for dname, cats, link in directory:
        body.append(f'<h2>{e(dname)}</h2>')
        for cname, cat_url, members in cats:
            items = ''.join(f'<li><a href="{link[t["id"]]}">{badge(t)}{e(short(t))}</a></li>' for t in members)
            body.append(f'<div class="panel card"><b><a href="{cat_url}">{e(cname)} rankings</a></b><ul class="cols">{items}</ul></div>')
    page(os.path.join(pub, 'teams', 'index.html'), '/teams/', f'All PCAHA minor hockey teams | {BRAND}',
         'Every PCAHA minor hockey team from U11 to U18, with standings, schedules, scores and game previews.', '\n'.join(body))

    # ---- privacy ----
    page(os.path.join(pub, 'privacy', 'index.html'), '/privacy/', f'Privacy | {BRAND}',
         f'What {BRAND} collects and what it doesn\'t.', '''<h1>Privacy</h1>
<div class="panel card">
<p>RinkRank publishes team results and season totals by jersey number for verified league games.</p>
<h2>Team data</h2>
<p>Scores, schedules and standings come from PCAHA's public game records. Leaders uses verified league sheets to show appearances, goals, assists, points and penalty minutes by sweater number. A number may be recognizable within a team or shared across players. We keep the source sheets private and do not display player names or photos.</p>
<h2>The Monday email</h2>
<p>If you sign up, we keep your email address and the teams you chose, and nothing else. We use them only to send the Monday email for those teams. We never sell or share them, and never send anything else.</p>
<p>Sign-ups are confirmed by email first, so nobody can sign you up without you knowing. Every email has a one-tap unsubscribe link; unsubscribing from everything removes your teams straight away.</p>
<p>Email addresses are stored with our email provider, Brevo, which sends the emails for us.</p>
<h2>On this site</h2>
<p>The teams you follow and your settings are saved in your own browser, not on our servers. RinkRank has no ads, no accounts and no tracking cookies.</p><p>We use Netlify request logs to measure traffic. We count clicks on selected sharing controls, email previews, accepted signup requests and new confirmation page loads. These counts can include automated requests. The event requests carry no form values, team IDs or tracking cookies. Netlify receives normal connection information, including IP address. We skip these additional requests when Global Privacy Control or Do Not Track is enabled.</p>
<h2>Questions</h2>
<p>RinkRank is a free, independent site and isn't affiliated with PCAHA, BC Hockey or Spordle.</p>
</div>''')

    # ---- sitemap and robots ----
    # The build timestamp does not establish when individual pages changed.
    sm = ''.join(f'<url><loc>{URL}{u}</loc></url>' for u, p in urls)
    with open(os.path.join(pub, 'sitemap.xml'), 'w') as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    with open(os.path.join(pub, 'robots.txt'), 'w') as f:
        # Keep search and link previews available under the wildcard group.
        for agent in ('GPTBot', 'ClaudeBot'):
            f.write(f'User-agent: {agent}\nDisallow: /\n\n')
        f.write(f'User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n')
    print(f'seo pages: {n_team} teams, {n_cat} rankings pages, {len(urls)} urls in sitemap')


if __name__ == '__main__':
    main()
