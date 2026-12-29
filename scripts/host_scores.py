"""Check reviewed organizer pages. No user-submitted URLs are fetched."""

from collections import defaultdict
from datetime import datetime
import json, re, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
from html.parser import HTMLParser
from urllib.error import HTTPError

# Fixed destination list: one request per host page, shared across events.
SOURCES = {
    "https://hockeynanaimo.com/tournaments/": "Nanaimo",
    "https://www.cvmha.ca/cvmha/Tournaments": "Cowichan Valley",
    "https://www.westkelownaminorhockey.com/wkmha/Tournaments": "West Kelowna",
    "https://nomha.com/tournaments/": "North Okanagan",
    "https://www.pentictonminorhockey.com/tournaments": "Penticton",
    "https://www.summerlandminorhockey.org/summerlandminorhockeyassociation/Tournaments": "Summerland",
    "https://rhafemaleclassic.ca/": "bc-3955",
    "https://www.nwmha.ca/U11C-tournament.cfm": "bc-4390",
    "https://www.nwmha.ca/U13C-tournament.cfm": "bc-4391",
    "https://www.langleyminorhockey.ca/u15-eagles-classic": "bc-4291",
    "https://burnabywildcats.ca/family-day-weekend-tournament/": "bc-4392",
    "https://mmhahockey.ca/tournaments": "Mission",
    "https://semiahmooravens.ca/tournaments": "Semiahmoo",
}
# Public organizer calendars verified for Jan 1–3. Require explicit division
# matching on multi-event pages. Ignore unrelated registration and league links.
JANUARY = {
    "https://pmha.bc.ca/tournaments/": "bc-4247",
    "https://www.crmha.ca/content/tournaments": "vi-07628170df12",
    "https://www.jdfminorhockey.com/content/tournaments1": "vi-212b0894c497",
    "https://www.lakecowichanminorhockey.com/content/tournaments": "vi-39a4484615c6",
    "https://comoxvalleyminorhockey.teamsnapsites.com/tournaments/": "vi-901bd606aa33",
    "https://www.avmha.com/tournaments/": "vi-a99cdd92faf9",
    "https://victoriaminorhockey.ca/tournaments/": "vi-whiteout",
}
SOURCES.update(JANUARY)
FILE = Path(__file__).with_name("island.json")


def targets(day, active_only=False):
    result = defaultdict(dict)
    for key, event in json.loads(FILE.read_text()).items():
        if event[3] < day or (active_only and event[2] > day):
            continue
        for url, host in SOURCES.items():
            if key == host or event[1].lower().startswith(host.lower() + " "):
                result[url][key] = event
    return result


class PublicPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.headings = []
        self.heading = False
        self.links = []
        self.anchor = None
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag in ("h1","h2","title"):self.heading=True
        if tag == "a":
            self.anchor = [dict(attrs).get("href") or "", ""]
        if tag == "table":
            self.table = []
        if tag == "tr":
            self.row = []
        if tag in ("td", "th"):
            self.cell = ""

    def handle_data(self, s):
        if self.heading:self.headings.append(s)
        if self.anchor is not None:
            self.anchor[1] += s
        if self.cell is not None:
            self.cell += s

    def handle_endtag(self, tag):
        if tag in ("h1","h2","title"):self.heading=False
        if tag == "a" and self.anchor is not None:
            self.links.append(self.anchor)
            self.anchor = None
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join(self.cell.split()))
            self.cell = None
        if tag == "tr" and self.table is not None and self.row is not None:
            self.table.append(self.row)
            self.row = None
        if tag == "table" and self.table:
            self.tables.append(self.table)
            self.table = None


def results_link(url, href, label):
    target = urljoin(url, href)
    try:
        parsed = urlsplit(target)
    except ValueError:
        return None
    if (
        parsed.scheme != "https"
        or parsed.query
        or parsed.fragment
        or re.search(r"[\\@\s]", target)
    ):
        return None
    if not re.search(
        r"\b(results?|scores?|standings|scoreboard|bracket)\b", label, re.I
    ):
        return None
    if re.search(r"register|roster|player|login|\.pdf|\.xlsx", target + label, re.I):
        return None
    if parsed.netloc == urlsplit(url).netloc or parsed.netloc in (
        "events.teamsnap.com",
        "page.spordle.com",
        "games.pcaha.ca",
        "northcentral.hisports.site",
    ):
        return target


def games(table, events, *, allow_schedule=False, require_age=False):
    if not table:
        return
    aliases = {
        "game #": "game",
        "game id": "game",
        "game number": "game",
        "home team": "home",
        "away team": "away",
        "visitor": "away",
        "visitor score": "away score",
        "division": "age",
        "age group": "age",
        "home goals": "home score",
        "away goals": "away score",
    }
    header = [aliases.get(c.lower(), c.lower()) for c in table[0]]
    if len(set(header)) != len(header) or not {
        "game",
        "date",
        "home",
        "away",
        "status",
    } <= set(header):
        return
    if any(re.search("player|roster|goalie|penalty|scorer", c) for c in header):
        return
    for row in table[1:]:
        if len(row) != len(header):
            continue
        r = dict(zip(header, row))
        if not re.fullmatch("[A-Za-z0-9_.-]{1,36}", r["game"]):
            continue
        final = re.fullmatch(r"FINAL(?: OT| SO)?", r["status"], re.I)
        if not final:
            if not allow_schedule or r["status"].lower() != "scheduled":
                continue
            try:
                start = datetime.strptime(r.get("time", ""), "%I:%M %p").strftime("%-I:%M %p")
            except ValueError:
                continue
        if final and not all(
            re.fullmatch("[0-9]{1,2}", r.get(k + " score","")) for k in ("home", "away")
        ):
            continue
        if not all(
            1 < len(r[k]) < 100 and not re.search(r"@|https?:|\d{7}|^TBD$", r[k], re.I)
            for k in ("home", "away")
        ):
            continue
        if r["home"] == r["away"]:
            continue
        for fmt in ("%Y-%m-%d", "%b %d, %Y", "%B %d, %Y"):
            try:
                day = datetime.strptime(r["date"], fmt).date().isoformat()
                break
            except ValueError:
                pass
        else:
            continue
        ages = set(re.findall(r"U\d+", r.get("age", "").upper()))
        if require_age and not ages:
            continue
        match = [
            k
            for k, e in events.items()
            if e[2] <= day <= e[3]
            and (ages.intersection(e[0].split("/")) or (not ages and len(events) == 1))
        ]
        if len(match) != 1:
            continue
        yield match[0], r["game"], dict(
            date=day,
            home=r["home"],
            away=r["away"],
            score=[int(r["away score"]), int(r["home score"])] if final else None,
            time="FINAL" if final else start,
            arena="",
        )


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def collect(results, day, discovery=False):
    checked = results.setdefault("_hostPages", {})
    now = int(time.time())
    opener = build_opener(NoRedirect)
    available = targets(day, not discovery)
    for url, events in sorted(
        available.items(),
        key=lambda item: not any(e[2] <= day <= e[3] for e in item[1].values()),
    ):
        if time.time() - now > 80:
            break
        previous = checked.get(url, {})
        if previous.get("blocked"):
            continue
        if (
            not any(e[2] <= day <= e[3] for e in events.values())
            and previous.get("day") == day
        ):
            continue
        try:
            with opener.open(url, timeout=7) as resp:
                if resp.status != 200 or resp.headers.get_content_type() != "text/html":
                    continue
                page = PublicPage()
                page.feed(resp.read(2500000).decode("utf-8", "replace"))
            checked[url] = {"day": day, "at": now}
            for href, label in page.links:
                link = results_link(url, href, label)
                if not link:
                    continue
                # A general association scoreboard is never assigned to a tournament.
                if url not in JANUARY and SOURCES[url] in events and re.search("2027", label + href):
                    results.setdefault("_hostLinks", {})[SOURCES[url]] = link
                else:
                    print("Review potential scoreboard for", urlsplit(url).hostname)
            count = 0
            for table in page.tables:
                if not table:
                    continue
                if (url in JANUARY or SOURCES[url] not in events) and not any(
                    c.lower() in ("division", "age", "age group") for c in table[0]
                ):
                    continue
                for key, gid, g in games(table, events, allow_schedule=True, require_age=url in JANUARY):
                    if g["score"] is not None and g["date"] > day:
                        continue
                    if g["score"] is None and results.get(key, {}).get(gid, {}).get("score") is not None:
                        continue
                    results.setdefault(key, {})[gid] = g
                    results.setdefault("_scoreChecks", {})[key] = now
                    count += 1
            print(
                "Host", urlsplit(url).hostname, len(events), "listings", count, "games"
            )
        except HTTPError as exc:
            if exc.code in (401, 403, 429):
                checked[url] = {"day": day, "blocked": True}
            print("Host unavailable", urlsplit(url).hostname, exc.code)
        except Exception as exc:
            print("Host unavailable", urlsplit(url).hostname, type(exc).__name__)
