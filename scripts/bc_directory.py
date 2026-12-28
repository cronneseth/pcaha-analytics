"""Read only public tournament names, dates and schedule IDs for 2026-27."""

import datetime as dt
import json
import re
from pathlib import Path

SOURCES = {
    "lm": "https://games.pcaha.ca/schedules",
    "nc": "https://northcentral.hisports.site/schedules",
}
FILE = Path(__file__).with_name("bc_schedules.json")


# Cloud requests to North Central returned HTTP 403 on Dec 28.
# Keep the verified directory and link to the public event pages.
NC_ENABLED = False


def dates(text):
    match = re.fullmatch(
        r"([A-Za-z]{3}) (\d+)(?:\s*-\s*(?:([A-Za-z]{3}) )?(\d+))?(?:, \d{4})?",
        text.strip(),
    )
    if not match:
        raise ValueError(text)
    m, d, n, e = match.groups()

    def day(month, num):
        value = dt.datetime.strptime(f"{month} {num} 2026", "%b %d %Y").date()
        return value.replace(year=2027 if value.month < 7 else 2026)

    a = day(m, d)
    if not n and e and int(e) < a.day:
        return a, (a.replace(day=28) + dt.timedelta(days=4)).replace(day=int(e))
    return a, day(n or m, e or d)


def region(name):
    if re.search("castlegar|trail|cranbrook|nelson|kootenay", name, re.I):
        return "Kootenays"
    if re.search("quesnel|PGMHA|WLMHA|100 mile|valemount|prince george", name, re.I):
        return "Northern BC & Cariboo"
    if re.search(
        "kelowna|vernon|lumby|penticton|salmon arm|monashee|sicamous|summerland|merritt|NOMHA|south ok|shuswap|revelstoke|boucherie|winfield|clearwater|logan lake|showdown at the lake|PMHA U18 Tier 3|novas winter|rumble in the jungle|warrior ultimate|battle in the valley",
        name,
        re.I,
    ):
        return "Okanagan & Interior"
    return "Other BC"


def directory(page, source):
    response = page.goto(SOURCES[source], wait_until="domcontentloaded")
    print(source, "HTTP", response.status if response else None)
    if response and response.status >= 400:
        raise ValueError(response.status)
    page.wait_for_selector("a.schedule-link")
    first = page.locator('a[aria-label="Go to first page"]')

    def advance(button):
        if not button.count() or button.evaluate(
            'a=>a.parentElement.classList.contains("disabled")'
        ):
            return False
        old = page.locator("a.schedule-link").first.get_attribute("href")
        button.click()
        page.wait_for_function(
            "old=>document.querySelector('a.schedule-link') && document.querySelector('a.schedule-link').getAttribute('href')!==old",
            arg=old,
        )
        return True

    advance(first)
    rows = {}
    for _ in range(40):
        batch = page.locator("a.schedule-link").evaluate_all(
            """links=>links.map(a=>[a.pathname.split('/').pop(),a.innerText.trim(),a.closest('tr').cells[2].innerText.trim()])"""
        )
        if not batch:
            raise ValueError("Empty directory")
        for sid, name, date in batch:
            if not re.fullmatch(r"\d+", sid) or re.search(
                "out of district|out of town", name, re.I
            ):
                continue
            try:
                a, b = dates(date)
            except ValueError:
                print("::warning::Check dates", sid, date)
                continue
            if (b - a).days > 31 or b < a or sid in ("199265", "199394"):
                continue
            ages = re.findall(r"\bU[ -]?(\d{1,2})", name, re.I)
            age = "/".join("U" + n for n in dict.fromkeys(ages)) or "Open"
            key = ("nc-" if source == "nc" else "") + sid
            rows[key] = [
                age,
                name,
                str(a),
                str(b),
                region(name) if source == "nc" else "Lower Mainland",
            ]
        if not advance(page.locator('a[aria-label="Go to next page"]')):
            break
    else:
        raise RuntimeError("Pagination limit")
    if len(rows) < 50:
        raise ValueError("Incomplete directory")
    return rows


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    previous = json.loads(FILE.read_text())
    data = {}
    ok = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for source in SOURCES:
            if source == "nc" and not NC_ENABLED:
                data.update({k: v for k, v in previous.items() if k.startswith("nc-")})
                print("North Central: directory links only")
                continue
            page = browser.new_page(timezone_id="America/Vancouver", locale="en-CA")
            cached = {
                k: v
                for k, v in previous.items()
                if k.startswith("nc-") == (source == "nc")
            }
            page.on(
                "response",
                lambda r: (
                    print(source, "response", r.status, r.request.resource_type)
                    if r.status >= 400
                    else None
                ),
            )
            try:
                batch = directory(page, source)
                if len(batch) < len(cached) * 0.9:
                    raise ValueError("Incomplete data")
                ok += 1
            except Exception as exc:
                print(
                    "::warning::Keeping previous schedules",
                    source,
                    type(exc).__name__,
                    page.title()[:80],
                )
                batch = cached
            data.update(batch)
            print(source, len(batch))
            page.close()
        browser.close()
    try:
        from bc_approved import refresh

        refresh()
        ok += 1
    except Exception as exc:
        print("::warning::Keeping previous BC approvals", type(exc).__name__)
    if not ok:
        raise ValueError("No directory refreshed")
    if FILE.exists() and len(data) < 0.9 * len(json.loads(FILE.read_text())):
        raise ValueError("Unexpected directory shrinkage")
    FILE.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    )
