"""The Monday email: one short note per followed team, sent through Brevo.

For each confirmed subscriber (a Brevo contact with a TEAMS attribute like
"u13:178148,u15:123"), builds that team's week from the published data:
last week's results, games waiting on a score, where they stand in their flight,
this week's games, and the flight standings. Sends from no-reply@rinkrank.net
with a one-tap unsubscribe link signed the same way as netlify/lib/rr.mjs.

Usage:
  python weekly_email.py <data dir>                          send to every subscriber
  python weekly_email.py <data dir> --preview u13:178148 out.html   write one email, send nothing
  python weekly_email.py <data dir> --test u13:178148 you@x.com     send one sample
Env: BREVO_API_KEY, RR_SECRET, optional SITE_URL and RR_FROM.
"""
import base64
import datetime as dt
import hashlib
import hmac
import html
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from insights import briefing, sections, league, scout
from crests import filename
from share import chance_word, local_time, ordinal, short

e = html.escape
SITE = (os.environ.get('SITE_URL') or 'https://rinkrank.net').rstrip('/')
FROM = {'name': 'RinkRank', 'email': os.environ.get('RR_FROM') or 'no-reply@rinkrank.net'}
API = 'https://api.brevo.com/v3'
INK, MUTED, LINE, BLUE, RED, GOOD, BAD, TIE = '#14202a', '#5b6b78', '#d8e0e6', '#1d5bb8', '#c8203a', '#1e7f4f', '#b3261e', '#8a6d1f'


def sign(email, team, action):
    mac = hmac.new(os.environ.get('RR_SECRET', '').encode(), f'{email.lower()}|{team}|{action}'.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).decode().rstrip('=')[:32]


def brevo(path, method='GET', body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'api-key': os.environ.get('BREVO_API_KEY', ''), 'accept': 'application/json',
                                          'content-type': 'application/json'})
    if not os.environ.get('BREVO_API_KEY'):
        sys.exit('BREVO_API_KEY is empty: add it under the repo\'s Settings > Secrets and variables > Actions.')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as err:
        sys.exit(f'Brevo said {err.code} for {method} {path}: {err.read().decode(errors="replace")[:400]}')


def subscribers():
    """{team key: [emails]} for every contact who follows at least one team."""
    out, off = {}, 0
    while True:
        page = brevo(f'/contacts?limit=500&offset={off}')
        cs = page.get('contacts') or []
        for c in cs:
            if os.getenv('RR_CATCHUP') == 'yes':
                created = c.get('createdAt')
                if not created or dt.datetime.fromisoformat(created.replace('Z','+00:00')) > dt.datetime(2026,12,14,14,7,tzinfo=dt.timezone.utc):
                    continue
            if c.get('emailBlacklisted'):
                continue
            for t in str((c.get('attributes') or {}).get('TEAMS') or '').split(','):
                if t.strip():
                    out.setdefault(t.strip(), []).append(c['email'].lower())
        off += len(cs)
        if len(cs) < 500:
            return out


def when(d, st):
    lt = local_time(st) if st else None
    day = dt.date.fromisoformat(d).strftime('%a %b %-d')
    return f"{day}, {lt.strftime('%-I:%M %p').lower().replace('am', 'a.m.').replace('pm', 'p.m.')}" if lt else day


def flight(D, t):
    for p in D['projections']:
        if p['kind'] != 'League':
            continue
        g = next((g for g in p['groups'] if any(r['id'] == t['id'] for r in g['rows'])), None)
        if g:
            rows = sorted(g['rows'], key=lambda r: (r.get('rk') or 999, -r['pts'], -r['xPts']))
            return p, g, rows
    return None, None, None


def sheet_note(b):
    through = dt.date.fromisoformat(b['through']).strftime('%b %-d')
    return (f'<p style="font-size:13px;color:{MUTED};margin:6px 0">'
            f'{b["covered"]} of {b["played"]} league games covered through {through}.</p>')


def tendencies(b):
    top = ' and '.join(f'#{int(n)}' for n in b.get('top', []))
    share = f' {top} scored {b["share"]}% of the goals.' if top else ''
    return (f'Across verified games, the team averages <b>{b["depth"]:g} distinct scorers</b> '
            f'and <b>{b["pim"]:g} penalty minutes</b> per game.{share}')


def league_report(t, h2):
    b = t.get('leaders')
    if not b or not b.get('covered'):
        return h2('Team Insights') + '<p>Waiting for verified league game sheets.</p>'
    rows = b['rows'][:5]
    result = h2('Team Insights') + f'<p style="margin:0">{tendencies(b)}</p>' + sheet_note(b)
    if not rows:
        return result
    header = ''.join(f'<th scope="col" style="padding:7px 2px">{col}</th>'
                     for col in ('#', 'GP', 'G', 'A', 'PTS', 'PIM'))
    lines = []
    for row in rows:
        cells = []
        for i, v in enumerate(row):
            emphasis = f'background:#eaf3ff;color:{BLUE};font-weight:bold;' if i == 4 else ''
            cells.append(f'<td style="{emphasis}padding:7px 2px;border-bottom:1px solid {LINE}">'
                         f'{"#" if i == 0 else ""}{int(v)}</td>')
        lines.append('<tr>'+''.join(cells)+'</tr>')
    return (result + h2('Leaders') +
            f'<table width="100%" style="border-collapse:collapse;text-align:center;font-size:15px">'
            f'<tr style="background:#143567;color:#fff">{header}</tr>{"".join(lines)}</table>'
            f'<p style="font-size:13px;color:{MUTED};margin:6px 0">Season totals by jersey number. '
            'Ranked by points, then goals. PIM means penalty minutes. Shared numbers combine totals.</p>')


def weekly_scouting(D, team, coming, today, info, h2):
    cutoff = today.isoformat()
    def recent(t):
        return sorted((x for x in t['log'] if x['k']=='League' and x['d'] < cutoff),
                      key=lambda x:x['d'])[-5:]
    ours = recent(team)
    parts = []
    if ours:
        record = '–'.join(str(sum(g['r']==r for g in ours)) for r in 'WLT')
        scored = sum(g['gf'] for g in ours)
        allowed = sum(g['ga'] for g in ours)
        parts.append(h2('Your team this week') + f'<p style="margin:0"><b>{e(short(team))}</b> went '
                     f'{record} over the last {len(ours)} league {"game" if len(ours)==1 else "games"}, '
                     f'scoring {scored} goals and allowing {allowed}.</p>')
        if len(ours)>=3:
            parts.append(f'<p style="margin:6px 0">{e(scout(team,cutoff).partition(". ")[2])}</p>')
    opponents = {}
    for day, oid, *_ in sorted(coming,key=lambda f:f[0]):
        opponents.setdefault(oid,[]).append(dt.date.fromisoformat(day).strftime('%a %b %-d'))
    if not opponents and 'next' in info:
        next_game = min((g for g in D['upcoming'] if league(D,g) and g['d']>=cutoff
                         and team['id'] in (g['h'],g['a'])),key=lambda g:(g['d'],g.get('st') or ''))
        oid = next_game['a'] if next_game['h']==team['id'] else next_game['h']
        opponents[oid]=[dt.date.fromisoformat(next_game['d']).strftime('%a %b %-d')]
    if opponents:
        parts.append(h2('Opponent scouting' if coming else 'Next scheduled opponent'))
    for oid, dates in opponents.items():
        opponent = D['teams'][str(oid)]
        theirs = recent(opponent)
        report = e(scout(opponent,cutoff))
        if len(ours)>=3 and len(theirs)>=3:
            attack = sum(g['gf'] for g in ours)/len(ours)
            defense = sum(g['ga'] for g in theirs)/len(theirs)
            report += (f'<p style="margin:8px 0"><b>What to watch</b> · Your team averaged {attack:.1f} goals '
                       f'over its last {len(ours)} league games. {e(short(opponent))} allowed {defense:.1f} '
                       f'per game over its last {len(theirs)}.</p>')
        b = opponent.get('leaders')
        if b and b.get('covered'):
            report += '<p style="margin:8px 0">'+tendencies(b)
            own = team.get('leaders')
            if own and own.get('covered'):
                diff = round(b['pim']-own['pim'],1)
                report += (f' That’s {abs(diff):g} {"more" if diff>0 else "fewer"} penalty minutes per game than your team.'
                           if diff else ' Both teams average the same penalty minutes per game.')
            report += '</p>'+sheet_note(b)
        parts.append(f'<div style="margin:10px 0;padding:12px;background:#edf5ff;border-left:4px solid {BLUE}">'
                     f'<b>{e(short(opponent))} · {", ".join(dates)}</b><br>{report}</div>')
    return ''.join(parts)


def build(D, div, t, today, *, preview=False):
    """(subject, html body without the footer) for one team's week, or None if nothing happened or is coming up."""
    nm, tid = short(t), t['id']
    tm = lambda i: D['teams'].get(str(i))
    def team_url(i):
        return SITE + ((tm(i) or {}).get('publicPath') or f'/#{div}-team-{i}')
    def game_url(i):
        return SITE + (D.get('gamePaths',{}).get(str(i)) or f'/#{div}-game-{i}-{tid}')
    tlink = lambda i, txt=None: (f'<a href="{team_url(i)}" style="color:{BLUE};text-decoration:none">{e(txt or short(tm(i)))}</a>'
                                 if tm(i) else 'TBD')
    week_ago, week_on = (today - dt.timedelta(days=7)).isoformat(), (today + dt.timedelta(days=7)).isoformat()
    played = [g for g in t['log'] if g['k']=='League' and week_ago <= g['d'] < today.isoformat()]
    waiting = [g for g in D.get('awaiting', []) if tid in (g['h'], g['a']) and league(D,g)]
    coming = []
    for g in D['upcoming']:
        if tid in (g['h'],g['a']) and league(D,g) and today.isoformat() <= g['d'] < week_on:
            home = tid==g['h']
            coming.append([g['d'],g['a'] if home else g['h'],home,g.get('ar'),(g['ph'] if home else g['pa'])+g['pt']/2,g.get('st'),g['g']])
    if not preview and not (played or waiting or coming):
        return None
    parts = []
    h2 = lambda s: f'<h2 style="font:800 18px/1.2 Impact,Arial Narrow,sans-serif;text-transform:uppercase;letter-spacing:.3px;margin:22px 0 8px;color:{INK}">{s}</h2>'

    # last week
    if played or waiting:
        rows = []
        for g in played:
            col = {'W': GOOD, 'L': BAD, 'T': TIE}[g['r']]
            word = {'W': 'Win', 'L': 'Loss', 'T': 'Tie'}[g['r']]
            ev = f" · {e(g['k'])}" if g.get('k') and g['k'] != 'League' else ''
            note = ''
            if g.get('q') is not None:
                if g['r'] == 'W' and g['q'] <= 35:
                    note = f" · an upset ({round(g['q'])}% going in)"
                elif g['r'] == 'L' and g['q'] >= 65:
                    note = f" · they were favoured ({round(g['q'])}%)"
            rows.append(f'<tr><td style="padding:6px 0;border-bottom:1px solid {LINE}"><b style="color:{col}">{word} {g["gf"]}-{g["ga"]}</b> '
                        f'{"vs" if g["h"] else "@"} {tlink(g["o"])}<br><span style="color:{MUTED};font-size:13px">'
                        f'{dt.date.fromisoformat(g["d"]).strftime("%a %b %-d")}{ev}{note}</span></td></tr>')
        for g in waiting:
            o = g['a'] if g['h'] == tid else g['h']
            rows.append(f'<tr><td style="padding:6px 0;border-bottom:1px solid {LINE}"><b style="color:{TIE}">Score coming</b> '
                        f'{"vs" if g["h"] == tid else "@"} {tlink(o)}<br><span style="color:{MUTED};font-size:13px">{e(when(g["d"], g.get("st")))}</span></td></tr>')
        parts.append(h2('Last seven days' if preview else 'Last week') + f'<table role="presentation" width="100%" style="border-collapse:collapse">{"".join(rows)}</table>')

    # where they stand
    p, grp, rows = flight(D, t)
    started = rows and any(r['gp'] > 0 for r in rows)
    race = ''
    if started:
        me = next(r for r in rows if r['id'] == tid)
        place = rows.index(me) + 1
        race = f"<b>{ordinal(place)} of {len(rows)}</b> in {e(grp.get('name') or p['name'])}, with a <b>{round(me['top'])}%</b> chance of a top-half finish."
        need = sorted([n for n in (me.get('need') or []) if n[1] >= 60], key=lambda n: n[0])
        if me.get('status'):
            race += f" {e(me['status'])}."
        elif me['top'] >= 90:
            race += ' On track for the top half.'
        elif me['top'] <= 5:
            race += ' The top half is a long shot now.'
        elif need and me.get('left'):
            race += f" Win {need[0][0]} of their {me['left']} league games left and that rises to about {round(need[0][1])}%."
        parts.append(h2('Where they stand') + f'<p style="margin:0">{race}</p>')

    parts.append(league_report(t, h2))

    # this week
    if coming:
        rows_ = []
        for f in coming:
            rows_.append(f'<tr><td style="padding:6px 0;border-bottom:1px solid {LINE}"><b>{e(when(f[0], f[5]))}</b><br>'
                         f'{"vs" if f[2] else "@"} {tlink(f[1])}{" · " + e(f[3]) if f[3] else ""}<br>'
                         f'<span style="color:{MUTED};font-size:13px">Going in: {e(chance_word(f[4]).lower())}'
                         f'{f" · <a href={chr(34)}{game_url(f[6])}{chr(34)} style={chr(34)}color:{BLUE}{chr(34)}>Scouting report</a>" if len(f) > 6 and f[6] else ""}</span></td></tr>')
        parts.append(h2('Next seven days' if preview else 'This week') + f'<table role="presentation" width="100%" style="border-collapse:collapse">{"".join(rows_)}</table>')

    info=briefing(D,t,today.isoformat())
    parts.append(weekly_scouting(D,t,coming,today,info,h2))
    for title,text in sections(info):
        if title != 'Opponent scouting':
            parts.append(h2(title)+f'<p style="margin:0">{text}</p>')
    parts.append(f'<p><a href="{SITE}/#{div}-weekly-{tid}" style="color:{BLUE}">See the full outlook and game-by-game picks →</a></p>')
    # standings
    if started:
        trs = ''.join(
            f'<tr style="{"background:#fff4d6;font-weight:700" if r["id"] == tid else ""}">'
            f'<td style="padding:5px 6px;border-bottom:1px solid {LINE}">{i + 1}</td>'
            f'<td style="padding:5px 6px;border-bottom:1px solid {LINE}">{tlink(r["id"])}</td>'
            f'<td style="padding:5px 6px;border-bottom:1px solid {LINE};text-align:right;white-space:nowrap">{r.get("w", 0)}-{r.get("l", 0)}-{r.get("t", 0)}</td>'
            f'<td style="padding:5px 6px;border-bottom:1px solid {LINE};text-align:right"><b>{r["pts"]}</b></td></tr>'
            for i, r in enumerate(rows))
        parts.append(h2(f"{e(grp.get('name') or 'Flight')} standings") +
                     f'<table role="presentation" width="100%" style="border-collapse:collapse;font-size:14px">'
                     f'<tr style="color:{MUTED};font-size:12px;text-transform:uppercase"><td style="padding:4px 6px">#</td><td style="padding:4px 6px">Team</td>'
                     f'<td style="padding:4px 6px;text-align:right">W-L-T</td><td style="padding:4px 6px;text-align:right">Pts</td></tr>{trs}</table>')

    # subject: lead with the result, then the next game
    bits = []
    if played:
        g = played[-1]
        bits.append(f"{'won' if g['r'] == 'W' else 'lost' if g['r'] == 'L' else 'tied'} {g['gf']}-{g['ga']}")
    if coming:
        f = coming[0]
        bits.append(f"next: {dt.date.fromisoformat(f[0]).strftime('%a')} {'vs' if f[2] else '@'} {short(tm(f[1])) if tm(f[1]) else 'TBD'}")
    subject = f"{nm}: {', '.join(bits)}" if bits else f"{nm}: your week"
    body = (f'<img src="{SITE}/crests/{filename(t)}" alt="" width="58" height="58" style="display:block">'
            f'<h1 style="font:800 26px/1.1 Impact,Arial Narrow,sans-serif;text-transform:uppercase;margin:6px 0 4px">{e(nm)}</h1>'
            f'<p style="margin:0;color:{MUTED};font-size:14px">{e(t["c"])} · league record {t["w"]}-{t["l"]}-{t["t"]}</p>' + ''.join(parts) +
            f'<p style="margin:24px 0 0"><a href="{team_url(tid)}" style="display:inline-block;background:{RED};color:#fff;font-weight:700;'
            f'padding:12px 20px;border-radius:999px;text-decoration:none">Open {e(nm)} on RinkRank</a></p>')
    # One service update in the normal team report only.
    if not preview and today == dt.date(2026, 12, 21):
        body = (f'<p style="background:#e2f5ee;color:#104d40;padding:12px;border-radius:8px"><strong>Scores are back!</strong> '
                f'RinkRank is updating PCAHA scores again. Thanks for sticking with us. Here’s the latest for {e(nm)}.</p>' + body)
    return subject, body


def write_preview(pub, D, div, team, today):
    """Build a recipient-free example using the same sections as Monday's send."""
    subject, body = build(D, div, team, dt.date.fromisoformat(today), preview=True)
    folder = os.path.join(pub, 'email-preview')
    os.makedirs(folder, exist_ok=True)
    filename = f"{div}-{team['id']}.html"
    with open(os.path.join(folder, filename), 'w', encoding='utf-8') as f:
        f.write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<base target="_top"><title>{e(subject)}</title>
<style>*{{box-sizing:border-box}}body{{margin:0 auto;max-width:560px;padding:18px;font:16px/1.5 Arial,sans-serif;color:{INK};overflow-wrap:anywhere}}
header{{border-bottom:1px solid {LINE};padding-bottom:14px;margin-bottom:18px}}small{{color:{MUTED}}}
@media(max-width:430px){{body{{padding:12px}}td,th{{padding:5px 2px!important;font-size:12px}}}}</style></head>
<body><header><strong><img src="{SITE}/v2/rink-crest.png" width="42" height="42" alt="" style="vertical-align:middle;margin-right:8px">RINK<span style="color:{RED}">RANK</span></strong> · Monday email sample<br>
<small>Based on team data as of {dt.date.fromisoformat(today).strftime('%b %-d, %Y')}. Your Monday edition covers the previous week and the week ahead.</small>
<p style="margin:8px 0 0"><b>Subject</b> &nbsp;{e(subject)}</p></header>{body}</body></html>""")


def wrap(body, email, team):
    unsub = f"{SITE}/api/unsubscribe?e={urllib.parse.quote(email)}&t={urllib.parse.quote(team)}&s={sign(email, team, 'unsub')}"
    unsub_all = f"{SITE}/api/unsubscribe?e={urllib.parse.quote(email)}&t=all&s={sign(email, 'all', 'unsub')}"
    return (f'<!doctype html><html><body style="margin:0;background:#f2f5f7"><div style="max-width:560px;margin:0 auto;padding:18px">'
            f'<p style="font:800 24px Impact,Arial Narrow,sans-serif;margin:0 0 10px;color:{INK}"><img src="{SITE}/v2/rink-crest.png" width="42" height="42" alt="" style="vertical-align:middle;margin-right:8px">RINK<span style="color:{RED}">RANK</span></p>'
            f'<div style="background:#fff;border:1px solid {LINE};border-radius:14px;padding:20px 22px;font:16px/1.55 Arial,Helvetica,sans-serif;color:{INK}">{body}</div>'
            f'<p style="font:12px/1.5 Arial,sans-serif;color:{MUTED};margin:14px 4px">You get this because you signed up for this team on RinkRank, '
            f'a free, independent stats site for PCAHA minor hockey families. It isn\'t affiliated with PCAHA, BC Hockey or Spordle, '
            f'and it\'s for fun, not betting. This address can\'t receive replies.<br>'
            f'<a href="{unsub}" style="color:{MUTED}">Unsubscribe from this team</a> · <a href="{unsub_all}" style="color:{MUTED}">Unsubscribe from everything</a> · '
            f'<a href="{SITE}/privacy/" style="color:{MUTED}">Privacy</a></p></div></body></html>'), unsub


def main():
    data = sys.argv[1]
    index = json.load(open(os.path.join(data, 'index.json')))
    from zoneinfo import ZoneInfo
    now = dt.datetime.now(ZoneInfo('America/Vancouver')).date()
    today = now - dt.timedelta(days=now.weekday())
    if os.getenv('RR_CATCHUP') == 'yes' and today.isoformat() != '2026-12-14':
        sys.exit('Expired catch-up issue')
    cache = {}

    def team(key):
        div, tid = key.split(':')
        if div not in cache:
            p = os.path.join(data, f'{div}.json')
            cache[div] = json.load(open(p)) if os.path.exists(p) else None
        D = cache[div]
        return (D, div, D['teams'].get(tid)) if D else (None, div, None)

    if '--preview' in sys.argv or '--test' in sys.argv:
        flag = '--preview' if '--preview' in sys.argv else '--test'
        key, dest = sys.argv[sys.argv.index(flag) + 1], sys.argv[sys.argv.index(flag) + 2]
        D, div, t = team(key)
        built = build(D, div, t, today)
        if not built:
            print('nothing to say for', key)
            return
        subject, body = built
        email = dest if flag == '--test' else 'parent@example.com'
        doc, unsub = wrap(body, email, key)
        if flag == '--preview':
            open(dest, 'w').write(doc)
            print('subject:', subject)
        else:
            brevo('/smtp/email', 'POST', {'sender': FROM, 'to': [{'email': dest}], 'subject': '[Test] ' + subject, 'htmlContent': doc})
            print('sent test to', dest, '-', subject)
        return

    from monday_guard import verify, accepted, ZONE
    instant = dt.datetime.now(ZONE)
    if not os.environ.get('RR_SECRET'):
        sys.exit('Missing unsubscribe key')
    verify(data,index,today,instant)
    seen = accepted(brevo,today,instant)
    subs = subscribers()
    sent = skipped = 0
    for key, emails in sorted(subs.items()):
        D, div, t = team(key)
        built = t and build(D, div, t, today)
        if not built:
            skipped += len(emails)
            continue
        subject, body = built
        tag = f"weekly-{today}-{key.replace(':','-')}"
        versions = []
        for em in sorted(set(emails)):
            if (em,tag) in seen or (em,subject.partition(':')[0]) in seen:
                continue
            doc, unsub = wrap(body, em, key)
            versions.append({'to': [{'email': em}], 'htmlContent': doc})
        for i in range(0, len(versions), 500):
            chunk = versions[i:i + 500]
            brevo('/smtp/email', 'POST', {'sender': FROM, 'subject': subject, 'htmlContent': chunk[0]['htmlContent'], 'messageVersions': chunk, 'tags': [tag]})
            sent += len(chunk)
    print(f'monday email: {sent} sent to {len(subs)} teams, {skipped} skipped (nothing this week)')


if __name__ == '__main__':
    main()
