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
