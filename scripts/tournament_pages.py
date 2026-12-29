"""Static navigation and metadata for the BC tournament directory."""

import datetime as dt
import json
import re
from html import escape

BASE = "https://rinkrank.net"
HUB = "/tournaments/"
REGIONS = {
    "Lower Mainland": "lower-mainland",
    "Vancouver Island": "vancouver-island",
    "Okanagan & Interior": "okanagan-interior",
    "Northern BC & Cariboo": "northern-bc-cariboo",
    "Kootenays": "kootenays",
}


def regional(region):
    return HUB + "region/" + REGIONS[region] + "/"


def period(a, b):
    first, last = map(dt.date.fromisoformat, (a, b))
    if a == b:
        return first.strftime("%b %-d, %Y")
    start = first.strftime("%b %-d" if first.year == last.year else "%b %-d, %Y")
    return start + " – " + last.strftime("%b %-d, %Y")


def meta(path, title, description, region=None):
    url = BASE + path
    trail = [("RinkRank", "/"), ("BC hockey tournaments", HUB)]
    if region and path != regional(region):
        trail.append((region, regional(region)))
    if path != HUB:
        trail.append((title, path))
    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": label, "item": BASE + href}
            for i, (label, href) in enumerate(trail, 1)
        ],
    }
    info = escape(description)
    data = json.dumps(crumbs, ensure_ascii=False).replace("<", r"\u003c")
    return f"""<meta name="description" content="{info}"><meta property="og:description" content="{info}">
<meta property="og:url" content="{url}"><meta property="og:type" content="website">
<script type="application/ld+json">{data}</script>"""


def region_nav():
    return (
        '<nav aria-label="Tournament regions">'
        + "".join(
            f'<a class="regionlink" href="{regional(r)}">{escape(r)}</a>'
            for r in REGIONS
        )
        + "</nav>"
    )


def related(sid, events, regions):
    age, _, a, _ = events[sid]
    region = regions[sid]
    choices = []
    for k, (group, name, start, end) in events.items():
        if k == sid or regions[k] != region or name == events[sid][1]:
            continue
        delta = (dt.date.fromisoformat(start) - dt.date.fromisoformat(a)).days
        overlap = bool(set(age.split("/")) & set(group.split("/")))
        choices.append((not overlap, abs(delta), start, k))
    html = f'<h2>More tournaments in {escape(region)}</h2><div class="grid">'
    for _, _, _, k in sorted(choices)[:3]:
        group, name, start, end = events[k]
        html += f'<article><small>{period(start,end)}</small><h3><a href="/tournaments/{k}/">{escape(name)}</a></h3></article>'
    return (
        html
        + f'</div><p><a href="{regional(region)}">Browse all {escape(region)} tournaments →</a></p>'
    )


def feature(active, upcoming):
    stats = []
    if active:
        stats.append(f"{active} events &amp; pools underway")
    if upcoming:
        stats.append(f"{upcoming} coming up")
    line = " · ".join(stats) or "Season results and standings"
    return f"""<aside aria-label="BC hockey tournaments" class="rr-tourney">
<a href="/tournaments/">
<svg aria-hidden="true" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6h24v9c0 9-5 15-12 15S12 24 12 15zM12 10H5c0 9 3 13 11 14M36 10h7c0 9-3 13-11 14M24 30v8m-9 4h18m-14-4h10"/><path fill="currentColor" stroke="none" d="m24 10 2 5 5 .3-4 3.4 1.3 5-4.3-3-4.3 3 1.3-5-4-3.4 5-.3z"/></svg>
<span><strong>BC Hockey Tournaments</strong><small>{line}</small></span>
<b><span>Schedules &amp; scores </span>→</b></a></aside>"""


FEATURE_CSS = """<style>
.rr-tourney{max-width:1080px;padding:0 24px;margin:17px auto 0}
.rr-tourney a{background:radial-gradient(circle at 85% 170%,transparent 0 105px,#ffffff1c 106px 108px,transparent 109px),linear-gradient(110deg,#112f64,#1453c3);color:#fff;display:flex;align-items:center;gap:15px;border-radius:16px;padding:16px 22px;box-shadow:0 4px 12px #112f641b}
.rr-tourney svg{width:42px;height:42px;color:#ffda75}
.rr-tourney strong{display:block;font-size:22px;letter-spacing:-.5px;line-height:1.2}
.rr-tourney small{display:block;margin-top:4px;color:#daeaff;font-size:14px;font-weight:550}
.rr-tourney b{margin-left:auto;white-space:nowrap;background:#fff;color:#113f90;border-radius:10px;padding:10px 15px}
.rr-tourney+main{margin-top:16px}
@media(max-width:660px){.rr-tourney{padding:0 14px;margin-top:12px}.rr-tourney a{padding:13px;gap:10px}.rr-tourney b span{display:none}.rr-tourney b{padding:4px 8px;font-size:18px}.rr-tourney strong{font-size:17px}.rr-tourney svg{width:31px;height:31px}.rr-tourney small{font-size:12px}}
</style>"""

# Host names are a fallback only when the schedule has no rink city.
CITIES = """North Vancouver|West Vancouver|Port Coquitlam|Fort St John|Prince George|Prince Rupert|Williams Lake|New Westminster|Port Moody|Maple Ridge|Campbell River|Powell River|Port Alberni|Salmon Arm|West Kelowna|White Rock|Dawson Creek|100 Mile House|Lake Cowichan|Vancouver|Victoria|Kelowna|Burnaby|Richmond|Coquitlam|Surrey|Delta|Langley|Abbotsford|Chilliwack|Nanaimo|Kamloops|Vernon|Penticton|Cranbrook|Smithers|Courtenay|Parksville|Terrace|Golden|Clearwater|Sicamous|Chetwynd|Vanderhoof|Houston|Revelstoke|Nelson|Castlegar|Trail|Fernie|Kimberley|Creston|Quesnel|Squamish|Whistler|Mission|Hope|Duncan|Sooke|Sidney|Langford|Kitimat|Merritt|Osoyoos|Summerland|Oliver|Grand Forks|Rossland|Invermere|Cranbrook|Sechelt|Gibsons|Comox|Colwood|Fort Nelson|Valemount|Mackenzie|Burns Lake|Tumbler Ridge""".split('|')


def locations(name, rows):
    cities = set()
    for game in rows:
        m = re.search(r' · ([A-Za-z .\x27-]+), BC$', game.get('arena') or '')
        if m:
            cities.add(m[1].strip().title())
    if not cities:
        match = re.match(r'(?:\d+(?:st|nd|rd|th) Annual )?('+'|'.join(CITIES)+r')\b', name, re.I)
        if match:
            cities.add(match[1].title())
    return sorted(cities)


def directory_links(kind, labels):
    return ''.join(f'<a class="regionlink" href="{directory_path(kind,x)}">{escape(x)}</a>' for x in labels)


def directory_path(kind, label):
    return HUB+kind+'/'+re.sub('[^a-z0-9]+','-',label.lower()).strip('-')+'/'


def browse(by_age, by_city):
    return ('<nav aria-label="Browse by age">'+directory_links('age',by_age)+'</nav>'
            '<details class="places"><summary>Browse by city or host community ('+str(len(by_city))+')</summary>'
            '<nav>'+directory_links('city',sorted(by_city))+'</nav></details>')


def directories(page, top, sections, groups, filters, live, kind, lookup):
    for label, ids in lookup.items():
        heading = label+(' Minor Hockey Tournaments in BC' if kind=='age' else ' Minor Hockey Tournaments')
        intro = top.replace('BC Minor Hockey Tournaments',escape(heading),1)
        if kind=='age':
            intro = re.sub('<select aria-label="Age group".*?</select>', '<input type="hidden" id="age" value="">', intro)
        note = ('Includes multi-division events that list '+label+'. Check the organizer’s schedule for your pool.'
                if kind=='age' else 'Based on published rink locations or the host community. Confirm your arena before travelling.')
        intro = intro.replace('Find a tournament, check a score or share your pool’s schedule.',escape(note))
        for i, group in enumerate(groups):
            cards = [row for row in sections[i] if re.search('data-sid="([^"]+)"',row[2])[1] in ids]
            if cards:
                intro+=f'<section><h2>{group}</h2><div class="grid">'+''.join(x[2] for x in sorted(cards,reverse=i==2))+'</div></section>'
        page(directory_path(kind,label), heading+' · 2026–27 Schedules & Scores',intro+filters+live,
             f'Browse {len(ids)} tournament and pool listings for {heading}, 2026–27. Find dates, schedules, scores and organizer links.')


def weekend(calendar, today):
    # Friday through Sunday in Vancouver, including the current weekend.
    friday = today + dt.timedelta(days=4-today.weekday())
    sunday = friday + dt.timedelta(days=2)
    picks = [(k,e) for k,e in calendar.items()
             if e['start'] <= sunday.isoformat() and e['end'] >= friday.isoformat()]
    if not picks:
        return ''
    picks.sort(key=lambda pair:(not pair[1]['scheduled'],pair[1]['start'],pair[1]['name']))
    cards, seen = [], set()
    for key,event in picks:
        place = event['place']
        if place in seen:
            continue
        seen.add(place)
        title = escape(event['name'])
        age = escape(event['age'])
        dates = period(event['start'],event['end'])
        cards.append(f'<a href="/tournaments/{key}/"><small>{escape(place)} · {age}</small><strong>{title}</strong><span>{dates} →</span></a>')
        if len(cards)==3:
            break
    return f"""<section class="rr-week" aria-label="Weekend tournaments">
<div><h2>This Weekend in BC Hockey</h2><a href="/tournaments/?weekend={friday.isoformat()}">View all {len(picks)} events &amp; pools →</a></div>
<nav>{''.join(cards)}</nav></section>"""


WEEK_CSS = """<style>
.rr-week{max-width:1080px;padding:0 24px;margin:16px auto;color:#102951}
.rr-week>div{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.rr-week h2{font-size:clamp(18px,2vw,22px);line-height:1.2;margin:0}
.rr-week a{color:#1552b0;font-size:14px;font-weight:750;text-decoration:none}
.rr-week nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:10px}
.rr-week nav a{display:flex;flex-direction:column;gap:5px;background:white;border:1px solid #d5e2f2;border-radius:15px;padding:13px 16px;white-space:normal}
.rr-week nav a:hover{border-color:#2461ac}
.rr-week small{color:#08705d;font-size:12px}
.rr-week strong{font-size:15px;line-height:1.25;color:#0f2751}
.rr-week span{margin-top:auto;font-size:12px}
@media(max-width:660px){.rr-week{padding:0 14px}.rr-week nav{display:flex;overflow-x:auto;scroll-snap-type:x mandatory}.rr-week nav a{flex:0 0 82%;scroll-snap-align:start}}
</style>"""
