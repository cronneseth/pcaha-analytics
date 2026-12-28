"""Import the date, division and association columns of the public VIAHA directory."""

import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.request import urlopen

import openpyxl

src = "https://viaha.org/resources/tournaments"
hosts = {
    "Alberni Valley": "https://www.avmha.com/tournaments/",
    "Cowichan Valley": "https://www.cvmha.ca/cvmha/Tournaments",
    "Comox Valley": "https://comoxvalleyminorhockey.teamsnapsites.com/tournaments/",
    "Victoria": "https://victoriaminorhockey.ca/tournaments/",
    "Nanaimo": "https://hockeynanaimo.com/tournaments/",
}


def extract(workbook):
    out = {}
    for date, level, host, *_ in list(
        openpyxl.load_workbook(
            workbook, read_only=True, data_only=True
        ).active.iter_rows(max_col=3, values_only=True)
    )[3:]:
        if not date:
            continue
        if not host:
            section = date
            continue
        host = host.strip().replace("Cowchan", "Cowichan")
        if host == "Victoria" and section == "U18" and date.startswith("Jan 1-3"):
            continue
        if host == "Nanaimo" and date.startswith("Dec 27"):
            continue
        nums = list(map(int, re.findall(r"\d+", date)))
        a = dt.datetime.strptime(f"{date[:3]} {nums[0]} {nums[-1]}", "%b %d %Y").date()
        if not dt.date(2026, 8, 1) <= a < dt.date(2027, 5, 1):
            continue
        b = a.replace(day=nums[-2])
        level = level.strip()
        if host == "Comox Valley" and date.startswith("Dec 28") and section == "U13":
            level = "Rep · Confirm tier with host"
        if host == "Cowichan Valley" and date.startswith("Dec 27") and section == "U13":
            level = "Ethan Stone Memorial"
        if host == "Comox Valley" and date.startswith("Jan 2") and section == "FEMALE":
            level = "Lightning " + level
        name = " ".join([host, section, level])
        age = (
            section
            if section != "FEMALE"
            else "/".join("U" + n for n in dict.fromkeys(re.findall(r"\d+", level)))
        )
        key = "vi-" + hashlib.sha256((name + str(a)).encode()).hexdigest()[:12]
        out[key] = [age, name, str(a), str(b), hosts.get(host, src)]
    out["vi-whiteout"] = [
        "U18",
        "Victoria U18 Recreational Holiday Whiteout",
        "2027-01-01",
        "2027-01-03",
        hosts["Victoria"],
    ]
    return out


if __name__ == "__main__":
    with urlopen(src, timeout=25) as page:
        link = re.search(
            r"/tournaments/[a-zA-Z0-9_-]*tournaments_by_division_2026-2027.xlsx",
            page.read().decode(),
            re.I,
        )
    if not link:
        raise ValueError("VIAHA directory unavailable")
    with urlopen("https://viaha.org" + link[0], timeout=25) as sheet:
        events = extract(io.BytesIO(sheet.read()))
    if len(events) < 100:
        raise ValueError("Incomplete VIAHA data")
    print("VIAHA listings", len(events))
    dest = Path(__file__).with_name("island.json")
    events.update(
        {k: v for k, v in json.loads(dest.read_text()).items() if k.startswith("bc-")}
    )
    dest.write_text(json.dumps(events, indent=1, ensure_ascii=False) + "\n")
