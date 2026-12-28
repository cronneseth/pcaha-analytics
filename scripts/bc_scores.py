"""Collect team-only games and standings from public HiSports tournament pages."""

import datetime as dt
import json
import re
import time
from bc_directory import FILE, SOURCES, NC_ENABLED

ROWS = """els=>els.map(e=>[
 e.querySelector('.game-meta a')?.pathname.split('/').pop(),
 e.querySelector('.game-meta')?.innerText.split('·')[0].trim(),
 e.querySelector('.game-time')?.innerText||'',
 e.querySelector('.game-surface')?.innerText||'',
 [...e.querySelectorAll('.team-name')].map(x=>x.innerText.trim()),
 [...e.querySelectorAll('.result')].map(x=>x.innerText.trim())])"""


def add_games(rows, sid, day, games):
    for source, gid, status, arena, names, scores in rows:
        if source != sid.split("-")[-1] or not re.fullmatch(
            r"[A-Za-z0-9_. -]{1,45}", gid or ""
        ):
            continue
        if re.search("CANCEL|POSTPON|SUSPEND", status, re.I):
            games.pop(gid, None)
            continue
        if len(names) != 2 or not all(names):
            continue
        final = (
            status.startswith("FINAL")
            and len(scores) == 2
            and all(re.fullmatch(r"\d{1,2}", v) for v in scores)
        )
        if not final and games.get(gid, {}).get("score"):
            continue
        games[gid] = dict(
            date=day,
            away=names[0],
            home=names[1],
            time=status.split(" - ")[0],
            arena=arena,
            score=list(map(int, scores)) if final else None,
        )


def scan(page, sid, entry, results, today):
    root = SOURCES["nc" if sid.startswith("nc-") else "lm"]
    response = page.goto(
        root + "/" + sid.split("-")[-1], wait_until="domcontentloaded", timeout=15000
    )
    if response and response.status in (401, 403, 429):
        raise PermissionError()
    page.wait_for_selector(".week-date.current", timeout=8000)
    dates = page.locator(".week-date").evaluate_all("els=>els.map(e=>e.title)")
    games = results.get(sid, {}).copy()
    observed = set()
    dates.sort(
        key=lambda title: dt.datetime.strptime(title, "%A %b %d, %Y").date().isoformat()
        != today
    )
    for title in dates:
        day = dt.datetime.strptime(title, "%A %b %d, %Y").date().isoformat()
        if not entry[2] <= day <= entry[3]:
            continue
        if (
            games
            and day != today
            and any(g["date"] == day for g in games.values())
            and entry[2] <= today <= entry[3]
        ):
            continue
        if page.locator(".week-date.current").first.get_attribute("title") != title:
            old = page.locator(".gamelist-row .game-meta").all_inner_texts()
            page.locator(f'.week-date[title="{title}"]').click()
            page.wait_for_function(
                """([title,old])=>document.querySelector('.week-date.current')?.title===title &&
            [...document.querySelectorAll('.gamelist-row .game-meta')].some(x=>!old.includes(x.innerText))""",
                arg=[title, old],
                timeout=7500,
            )
        page.wait_for_selector(".gamelist-row .team-name", timeout=6000)
        rows = page.locator(".gamelist-row").evaluate_all(ROWS)
        for _ in range(5):
            page.wait_for_timeout(550)
            nxt = page.locator(".gamelist-row").evaluate_all(ROWS)
            if rows == nxt:
                break
            rows = nxt
        if rows and any(r[0] == sid.split("-")[-1] and len(r[4]) == 2 for r in rows):
            observed.add(day)
        add_games(rows, sid, day, games)
        if games:
            results[sid] = games
    raw = page.evaluate(
        """()=>[...document.querySelectorAll('table')].filter(t=>t.rows[0]?.innerText.includes('PTS') && [...t.rows[0].cells].some(c=>c.innerText.trim()==='Team') && !t.rows[0].innerText.includes('Player')).map(t=>[...t.rows].map(r=>[...r.cells].map(c=>c.innerText.trim())))"""
    )
    groups = []
    for headers, *rows in raw:
        if not {"Team", "GP", "W", "L", "PTS"} <= set(headers) or not rows:
            continue
        keep = [
            headers.index(k)
            for k in ["RK", "Team", "GP", "W", "L", "T", "SP", "PTS", "GF", "GA"]
            if k in headers
        ]
        if all(len(r) == len(headers) for r in rows):
            groups.append([[r[j] for j in keep] for r in [headers] + rows])
    if groups:
        results.setdefault("_tables", {})[sid] = dict(
            checked=int(time.time()), groups=groups
        )
    return (
        len(games)
        if observed and (not entry[2] <= today <= entry[3] or today in observed)
        else 0
    )


def refresh(results, today, found=()):
    from playwright.sync_api import sync_playwright

    events = json.loads(FILE.read_text())
    checked = results.setdefault("_regionalChecks", {})
    pending = []
    verified = set()
    attempts = results.setdefault("_attempted", {})
    for sid, e in events.items():
        if sid.startswith("nc-") and not NC_ENABLED:
            continue
        active = e[2] <= today <= e[3]
        if sid in found:
            continue
        if (
            not active
            and not sid.startswith("nc-")
            and results.get(sid)
            and sid not in checked
            and e[3] < today
        ):
            # Reconcile recent score corrections once after the event.
            if (dt.date.fromisoformat(today) - dt.date.fromisoformat(e[3])).days > 3:
                continue
        if not active and checked.get(sid, "") > e[3]:
            continue
        if not active and checked.get(sid) == today:
            continue
        pending.append(
            (0 if active else 1 if e[2] > today else 2, attempts.get(sid, 0), e[2], sid)
        )
    start = time.monotonic()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(timezone_id="America/Vancouver", locale="en-CA")
        blocked = []
        page.on(
            "response",
            lambda r: (
                blocked.append(r.status)
                if r.status in (401, 403, 429) and "spordle.com/api/" in r.url
                else None
            ),
        )
        for idx, (priority, _, _, sid) in enumerate(sorted(pending)):
            if blocked or (priority and (time.monotonic() - start > 120 or idx >= 18)):
                break
            attempts[sid] = int(time.time())
            try:
                count = scan(page, sid, events[sid], results, today)
                if count:
                    results.setdefault("_scoreChecks", {})[sid] = int(time.time())
                    if any(g["date"] == today for g in results[sid].values()):
                        verified.add(sid)
                    checked[sid] = today
                    print("BC schedule", sid, count, "games")
            except PermissionError:
                break
            except Exception as exc:
                print("::warning::Schedule unavailable", sid, type(exc).__name__)
        browser.close()
    print(
        "Regional schedules with games",
        sum(bool(results.get(k)) for k in events if k.startswith("nc-")),
    )
    return verified
