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


def feature(active, upcoming, weekend_link=""):
    stats = []
    if active:
        stats.append(f"{active} events &amp; pools underway")
    if upcoming:
        stats.append(f"{upcoming} coming up")
    line = " · ".join(stats) or "Season results and standings"
    return f"""<aside aria-label="BC hockey tournaments" class="rr-tourney">
<div class="rr-strip">
<svg aria-hidden="true" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6h24v9c0 9-5 15-12 15S12 24 12 15zM12 10H5c0 9 3 13 11 14M36 10h7c0 9-3 13-11 14M24 30v8m-9 4h18m-14-4h10"/><path fill="currentColor" stroke="none" d="m24 10 2 5 5 .3-4 3.4 1.3 5-4.3-3-4.3 3 1.3-5-4-3.4 5-.3z"/></svg>
<div><strong>BC Hockey Tournaments</strong>{weekend_link or f"<small>{line}</small>"}</div>
<a class="rr-all" href="/tournaments/" aria-label="All tournament schedules and scores"><span>Schedules &amp; scores </span>→</a></div></aside>"""


FEATURE_CSS = """<style>
.rr-tourney{max-width:1080px;padding:0 24px;margin:17px auto 0}
.rr-strip{position:relative;background:radial-gradient(circle at 85% 170%,transparent 0 105px,#ffffff1c 106px 108px,transparent 109px),linear-gradient(110deg,#112f64,#1453c3);color:#fff;display:flex;align-items:center;gap:15px;border-radius:16px;padding:16px 22px;box-shadow:0 4px 12px #112f641b}
.rr-tourney svg{width:42px;height:42px;color:#ffda75}
.rr-tourney strong{display:block;font-size:22px;letter-spacing:-.5px;line-height:1.2}
.rr-tourney small{display:block;margin-top:4px;color:#daeaff;font-size:14px;font-weight:550}
.rr-strip a{text-decoration:none;font-weight:750}
.rr-strip .rr-week{display:inline-block;position:relative;z-index:1;color:#ffdf85;font-size:14px;padding:6px 0;margin-bottom:-6px}
.rr-strip .rr-week:hover{text-decoration:underline}
.rr-strip .rr-all:after{content:"";position:absolute;inset:0;border-radius:16px}
.rr-strip .rr-all{margin-left:auto;white-space:nowrap;background:#fff;color:#113f90;border-radius:10px;padding:10px 15px}
.rr-tourney+main{margin-top:16px}
@media(max-width:660px){.rr-tourney{padding:0 14px;margin-top:12px}.rr-strip{padding:13px;gap:10px}.rr-strip .rr-week{font-size:12px}.rr-strip svg{flex:none}.rr-strip .rr-all span{display:none}.rr-strip .rr-all{padding:4px 8px;font-size:18px}.rr-tourney strong{font-size:17px}.rr-tourney svg{width:31px;height:31px}.rr-tourney small{font-size:12px}}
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
    count = sum(e['start'] <= sunday.isoformat() and e['end'] >= friday.isoformat()
                for e in calendar.values())
    if not count:
        return ''
    return f'<a class="rr-week" href="/tournaments/?weekend={friday.isoformat()}">This weekend · {count} events &amp; pools →</a>'


def official_board(url, embed):
    """Keep the organizer's live view distinct from the static draw."""
    note = '<article><strong>Schedule as of December 29</strong><p>Check the official draw for changes, confirmed playoff teams and scores. Results here are hosted by the organizer.</p>'
    if not embed:
        return note+f'<a href="{escape(url)}">Open the River City Showdown on Spordle ↗</a></article>'
    return note+f"""
    <details id="official-board"><summary style="cursor:pointer;color:#1554ba">View official games and scores</summary>
    <p>Choose a date on the board. It reloads every 30 minutes while open and visible.</p>
    <iframe title="Official tournament games" data-source="{escape(url)}" referrerpolicy="no-referrer"
      sandbox="allow-scripts allow-same-origin allow-popups" style="width:100%;height:65vh;border:0"></iframe>
    <a href="{escape(url)}">Open full schedule ↗</a></details></article>
    <script>
    (()=>{{
      const panel=document.querySelector('#official-board'),frame=panel.querySelector('iframe')
      let last=0
      function refresh(){{
        if(panel.open && !document.hidden && Date.now()-last>=1800000){{
          last=Date.now()
          frame.src=frame.dataset.source
        }}
      }}
      panel.addEventListener('toggle',refresh)
      document.addEventListener('visibilitychange',refresh)
      setInterval(refresh,30000)
    }})()
    </script>"""
