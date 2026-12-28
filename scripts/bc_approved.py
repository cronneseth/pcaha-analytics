"""Public event listings only. Never persist contacts or administrative fields."""

import datetime as dt
import json
from pathlib import Path
import re
from urllib.request import urlopen
from urllib.parse import urlsplit

API = "https://www.bchockey.net/api/jotform/getapprovedtournaments"
DIRECTORY = "https://www.bchockey.net/member-info/tournaments"
# The daily GitHub job already tracks this host-listings file. Preserve VIAHA rows.
LISTINGS = Path(__file__).with_name("island.json")
REGIONS = {
    "Vancouver Island": "Vancouver Island",
    "Okanagan": "Okanagan & Interior",
    "Lower Mainland": "Lower Mainland",
    "North West": "Northern BC & Cariboo",
    "North Central": "Northern BC & Cariboo",
    "North East / Yukon": "Northern BC & Cariboo",
    "East Kootenay": "Kootenays",
    "West Kootenay": "Kootenays",
}
# Reviewed overlaps with PCAHA, VIAHA and North Central by host/date/division.
COVERED = set(
    "3878 3879 3925 3932 3943 3961 3964 3967 3970 3980 3996 3997 3999 4000 4008 4014 4042 4043 4044 4045 4046 4051 4052 4058 4065 4066 4069 4075 4076 4077 4078 4088 4089 4090 4121 4122 4128 4130 4146 4147 4158 4159 4161 4162 4164 4166 4168 4169 4182 4186 4188 4190 4191 4192 4193 4207 4216 4222 4235 4242 4248 4249 4250 4257 4287 4288 4289 4290 4294 4296 4297 4298 4299 4300 4302 4312 4313 4314 4318 4319 4320 4321 4322 4324 4327 4347 4348 4349 4350 4351 4352 4353 4386 4455 4555 4574".split()
)


def clean(s):
    return " ".join((s or "").split())


def link(value):
    try:
        url = urlsplit(clean(value))
        if (
            url.scheme == "https"
            and re.fullmatch(r"[a-zA-Z0-9.-]+\.(?:ca|org|com|net|hockey)", url.netloc)
            and not url.query
            and not url.fragment
            and not re.search(r"[\\@\s]", value)
        ):
            return url.geturl()
    except ValueError:
        pass
    return DIRECTORY


def extract(rows):
    out = {}
    for row in rows:
        sid = str(row["id"])
        if (
            not sid.isdigit()
            or sid in COVERED
            or row["season"] != "2026-2027"
            or clean(row["status"]) != "Approved"
        ):
            continue
        a, b = row["startDate"][:10], row["endDate"][:10]
        # Mackenzie MHA confirms January 9–10. The original approval has the wrong end year.
        if sid == "4516" and (a, b) == ("2027-01-09", "2026-01-10"):
            b = "2027-01-10"
        if not "2026-12-29" <= a <= "2027-06-30":
            continue
        if not a <= b <= "2027-06-30":
            print("::warning::Invalid dates for approval", sid)
            continue
        if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days > 31:
            continue
        host = re.split(
            r"\s+minor hockey\b", clean(row["nameOfAssociation"]), flags=re.I
        )[0]
        if re.search(
            r"yukon|whitehorse", host + " " + clean(row.get("location")), re.I
        ):
            continue
        region = REGIONS.get(row["district"])
        if not region:
            continue
        title = clean(row["tournamentTitle"])
        if not title or not host:
            continue
        if host.isupper():
            host = host.title()
        if title.isupper():
            title = re.sub(r"\bu(\d+)", r"U\1", title.title(), flags=re.I)
        if not title.lower().startswith(host.lower()):
            title = host + " · " + title
        ages = re.findall(r"U\d+", row["division"].upper())
        if sid == "4004":
            ages = ["U7", "U9", "U11", "U13", "U15", "U18"]
        age = "/".join(dict.fromkeys(ages)) or "Open"
        url = link(row.get("website") or "")
        if sid == "4516":
            url = (
                "https://mackenzieminorhockey.ca/tournaments/tournament-schedules-info/"
            )
        if sid in ("4009", "4010"):
            url = "https://richmondjetsmha.com/tournaments/"
        url = {
            "3924": "https://www.wickfest.com/surrey2027",
            "4390": "https://www.nwmha.ca/U11C-tournament.cfm",
            "4391": "https://www.nwmha.ca/U13C-tournament.cfm",
            "4010": "https://richmondjetsmha.com/tournaments/richmond-spring-classic/richmond-jets-spring-classic-home/",
        }.get(sid, url)
        if sid in ("3892", "3893", "3894", "3895"):
            url = "https://www.westkelownaminorhockey.com/wkmha/Tournaments"
        out["bc-" + sid] = [age, title, a, b, url, region]
    return out


def update(rows):
    old = json.loads(LISTINGS.read_text())
    new = extract(rows)
    if len(new) < max(150, sum(k.startswith("bc-") for k in old) * 0.9):
        raise ValueError("Partial approval feed")
    combined = {k: v for k, v in old.items() if not k.startswith("bc-")}
    combined.update(new)
    LISTINGS.write_text(
        json.dumps(combined, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    )
    print("Additional BC Hockey listings", len(new))


def refresh():
    with urlopen(API, timeout=55) as response:
        update(json.load(response)["msg"])


if __name__ == "__main__":
    refresh()
