"""Read public organizer links. Report candidates without changing published scores."""

import asyncio, csv, datetime as dt, json, os, re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent
SOURCES = json.loads((ROOT / "score_sources.json").read_text())
EVENTS = json.loads((ROOT / "island.json").read_text())
TODAY = dt.datetime.now(ZoneInfo("America/Vancouver")).date().isoformat()
SIGNAL = re.compile(
    r"\b(results?|scores?|scoreboard|standings|brackets?|playoffs?|game centre|game schedule|tournament schedule|schedule of games|tournament draw|game draw|live scoring|classement|résultats)\b",
    re.I,
)
EXCLUDE = re.compile(
    r"\b(resources?|scoreclocks?|score clocks?|timekeepers?|scorekeeping|register|registration|login|apply|contact|payments?|rosters?|player[s]?|stats|discipline|staff|officials|practice|rules|ice schedule|scorekeeper|scorekeeping|coach|clinics?|tickets?|tryouts?|standings archive)\b",
    re.I,
)


def host(url):
    return urlsplit(url).netloc.lower().removeprefix("www.")


def safe(base, href):
    try:
        link = urlsplit(urljoin(base, href))
        if link.scheme != "https" or not re.fullmatch(
            r"[\w.-]+\.[a-z]{2,15}", link.netloc, re.ASCII
        ):
            return ""
        if not re.fullmatch(r"[a-zA-Z0-9/_.~%-]*", link.path) or len(link.path) > 230:
            return ""
        if re.search(
            r"%40|%0[ad]|token|passwd|secret|sign-?in|unsubscribe|download/private",
            link.path,
            re.I,
        ):
            return ""
        if link.query and not re.fullmatch(
            r"(?:id|scheduleId|tournamentId|eventId)=\d+", link.query, re.I
        ):
            return ""
        return link._replace(fragment="").geturl()
    except ValueError:
        return ""


def candidates(page, links):
    out = {}
    for href, label in links:
        link = safe(page, href)
        if not link or link.rstrip("/") == page.rstrip("/"):
            continue
        text = re.sub(r"[_/-]", " ", label + " " + urlsplit(link).path)
        if EXCLUDE.search(text) or re.search(r"\b20(?:1\d|2[0-5])\b", text):
            continue
        if SIGNAL.search(text) or re.search(
            r"/(?:schedules|tournaments|events)/\d+(?:/|$)", link
        ):
            out[link] = text
    return out


def match(event, options, shared):
    age, name, a, b = event[:4]
    keywords = {
        w
        for w in re.findall("[a-z]{4,}", name.lower().split(" · ")[-1])
        if w
        not in "tournament recreation recreational hockey minor classic association tier female rep jamboree memorial winter home spring annual".split()
    }
    ranked = []
    for link, label in options.items():
        ages = set(re.findall(r"\bu\s?(\d{1,2})", label.lower()))
        if ages and not ages.intersection(re.findall(r"\d+", age)):
            continue
        overlap = keywords.intersection(re.findall("[a-z]{4,}", label.lower()))
        if shared and not (ages or overlap or a in label):
            continue
        ranked.append((len(overlap) * 3 + bool(ages) + 2 * (a in label), link))
    return [url for _, url in sorted(ranked, reverse=True)[:5]]


async def scan(browser, seed):
    context = await browser.new_context(service_workers="block")
    page = await context.new_page()
    allowed = host(seed)

    async def guard(route):
        r = route.request
        if (
            r.method != "GET"
            or r.resource_type in ("image", "font", "media", "websocket")
            or (
                r.is_navigation_request()
                and (
                    r.frame != page.main_frame
                    or host(r.url) != allowed
                    or not r.url.startswith("https://")
                )
            )
        ):
            return await route.abort()
        await route.continue_()

    await context.route("**/*", guard)

    async def read(url):
        if not robot.can_fetch("*", url):
            return "robots excluded", []
        response = await page.goto(url, wait_until="domcontentloaded", timeout=14000)
        if not response or response.status >= 400:
            return "HTTP " + str(response.status if response else "unavailable"), []
        if host(page.url) != allowed or re.search(
            r"just a moment|access denied|verify you are human|browser not supported|captcha",
            await page.title(),
            re.I,
        ):
            return "restricted", []
        await page.wait_for_timeout(1800 if allowed == "page.spordle.com" else 650)
        links = await page.locator("a[href],iframe[src]").evaluate_all(
            """items=>items.filter(x=>x.getClientRects().length).map(x=>[x.href||x.src,(x.innerText||x.title||'').trim().slice(0,150)])"""
        )
        if not links:
            return "no readable links", []
        return "checked", links

    try:
        response = await context.request.get(
            urljoin(seed, "/robots.txt"), timeout=9000, max_redirects=0
        )
        if response.status in (401, 403, 429) or response.status >= 500:
            return "robots HTTP " + str(response.status), {}, seed
        robot = RobotFileParser()
        rules = await response.text() if response.ok else ""
        if 300 <= response.status < 400:
            dest = safe(seed, response.headers.get("location", ""))
            if not dest or host(dest) != allowed:
                return "robots redirect", {}, seed
            response = await context.request.get(dest, timeout=9000, max_redirects=0)
            if response.status not in (200, 404):
                return "robots unavailable", {}, seed
            rules = await response.text() if response.ok else ""
        robot.parse(rules.splitlines())
        status, links = await read(seed)
        if status != "checked":
            return status, {}, seed
        url = page.url
        found = candidates(url, links)
        for href, label in links:
            dest = safe(url, href)
            if not dest or host(dest) != allowed or dest.rstrip("/") == url.rstrip("/"):
                continue
            if not re.fullmatch(
                r"(?:(?:home|our|upcoming|2026.27) )?tournaments?(?: central| info)?",
                label.strip(),
                re.I,
            ):
                continue
            if "tournament" in urlsplit(url).path.lower():
                break
            try:
                sub, more = await read(dest)
                if sub == "checked":
                    found.update(candidates(page.url, more))
                    return "checked", found, dest
                return "partial - " + sub, found, seed
            except Exception:
                return "partial - unavailable", found, seed
        return status, found, seed
    except Exception as exc:
        msg = str(exc).lower()
        for needle, reason in (
            ("cert", "TLS unavailable"),
            ("name_not_resolved", "DNS unavailable"),
            ("enotfound", "DNS unavailable"),
            ("aborted", "redirect or navigation failed"),
            ("timeout", "timeout"),
        ):
            if needle in msg:
                return reason, {}, seed
        return "page unavailable", {}, seed
    finally:
        await context.close()


async def run():
    from playwright.async_api import async_playwright
    from organizer_feeds import approved, extract, read as read_table

    targets = defaultdict(list)
    for key, url in SOURCES.items():
        if key in EVENTS and EVENTS[key][3] >= TODAY:
            targets[url].append(key)
    previous = Path("previous/seen.json")
    seen = json.loads(previous.read_text()) if previous.exists() else {}
    report = []
    connected = {}
    table_cache = {}
    new = []
    sem = asyncio.Semaphore(5)
    locks = defaultdict(asyncio.Lock)
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        async def check(seed, keys):
            async with locks[host(seed)], sem:
                status, links, source = await scan(browser, seed)
                for key in keys:
                    event = EVENTS[key]
                    urls = match(event, links, len(keys) > 1)
                    # Also check the latest approved event URL when the host website
                    # changes. Never fetch a new destination without review.
                    latest = event[4]
                    if (
                        latest != seed
                        and latest not in urls
                        and SIGNAL.search(urlsplit(latest).path.replace("-", " "))
                        and safe(seed, latest)
                        and not EXCLUDE.search(latest)
                    ):
                        urls.append(latest)
                    # Inspect approved public tournament pages only. All other links remain review-only.
                    if status == 'checked' and event[2] <= (dt.date.fromisoformat(TODAY)+dt.timedelta(days=14)).isoformat():
                        for candidate in dict.fromkeys([source]+urls):
                            if not approved(key,candidate):continue
                            path=urlsplit(candidate).path.lower()
                            if not re.search(r'tournament|schedule|standings|results|scoreboard|jamboree|classic|showdown',path):continue
                            if candidate not in table_cache:
                                try:
                                    table_cache[candidate]=await asyncio.to_thread(read_table,candidate)
                                except Exception:
                                    table_cache[candidate]=''
                            if not table_cache[candidate]:break
                            if extract(key,candidate,table_cache[candidate]):
                                connected[key]=candidate
                                break
                    for url in urls:
                        if url not in seen.get(key, []):
                            new.append((key, url))
                    seen[key] = sorted(set(seen.get(key, [])) | set(urls))
                    report.append([key, *event[:4], status, source, " | ".join(urls)])

        await asyncio.gather(*(check(s, ks) for s, ks in targets.items()))
        await browser.close()
    counts = Counter(r[5] for r in report)
    out = Path("report")
    out.mkdir(exist_ok=True)
    (out / "connected.json").write_text(json.dumps(dict(date=TODAY,sources=connected),sort_keys=True))
    print("Verified compatible public draws",len(connected))
    (out / "seen.json").write_text(json.dumps(seen, sort_keys=True))
    with (out / "coverage.csv").open("w", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Listing",
                "Division",
                "Tournament",
                "Start",
                "End",
                "Source status",
                "Page",
                "Possible links for review",
            ]
        )
        for row in sorted(report, key=lambda x: (x[3], x[0])):
            w.writerow(
                ["'" + v if v.startswith(("=", "+", "-", "@")) else v for v in row]
            )
    (out / "new.json").write_text(json.dumps(new, indent=2))
    summary = [
        f"## Tournament link check · {TODAY}",
        f"{len(report)} listings across {len(targets)} source pages. {len(new)} new candidate matches for review.",
        "",
        "Only validated game tables are eligible for the score job. Other links require review.",
        "",
    ]
    summary.extend(f"- {k} — {v} listings" for k, v in counts.most_common())
    summary += [
        "",
        "Use coverage.csv for the full report and new.json for new matches.",
    ]
    for key, url in new[:30]:
        summary.append(f"- {key} · {EVENTS[key][2]} · {host(url)}")
    print("\n".join(summary))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n".join(summary) + "\n")
    if targets and not counts["checked"]:
        raise RuntimeError("No pages readable")


if __name__ == "__main__":
    asyncio.run(run())
