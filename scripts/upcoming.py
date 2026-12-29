"""Track meaningful changes to published event pages and create a rolling sitemap."""
import datetime as dt
from hashlib import sha256
import json
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

BASE = 'https://rinkrank.net/'
PACIFIC = ZoneInfo('America/Vancouver')


def fetch(name):
    with urllib.request.urlopen(BASE + name, timeout=35) as response:
        return json.load(response)


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def window(events, today):
    end = (today + dt.timedelta(days=13)).isoformat()
    return sorted((k for k, e in events.items() if e['end'] >= today.isoformat() and e['start'] <= end),
                  key=lambda k: (max(events[k]['start'], today.isoformat()), not events[k]['scheduled'], k))


def generate(events, scores, previous, now):
    state = {}
    for k, event in events.items():
        payload = [event, scores.get(k), scores.get('_hostLinks', {}).get(k)]
        for field in ('_host', '_tables'):
            item = scores.get(field, {}).get(k) or {}
            payload.append({key: v for key, v in item.items() if key not in ('checked', 'checkedAt')})
        fingerprint = digest(payload)
        old = previous.get(k, {})
        updated = old.get('updated')
        if old.get('hash') and old['hash'] != fingerprint:
            updated = now.isoformat(timespec='seconds')
        state[k] = dict(hash=fingerprint, updated=updated)
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    keys = window(events, now.astimezone(PACIFIC).date())
    for key in keys:
        entry = ET.SubElement(root, 'url')
        ET.SubElement(entry, 'loc').text = BASE+'tournaments/'+key+'/'
        if state[key]['updated']:
            ET.SubElement(entry, 'lastmod').text = state[key]['updated']
    return state, ET.tostring(root, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    folder = Path('published')
    folder.mkdir(exist_ok=True)
    file = folder/'changes.json'
    events, scores = fetch('tournament-calendar.json'), fetch('tournament-results.json')
    if not events or not scores.get('_checkedAt'):
        raise ValueError('Incomplete feed')
    state, xml = generate(events, scores, json.loads(file.read_text()) if file.exists() else {}, dt.datetime.now(dt.timezone.utc))
    file.write_text(json.dumps(state, sort_keys=True, indent=1))
    (folder/'upcoming.xml').write_bytes(xml)
    print(len(ET.fromstring(xml)), 'active and upcoming events and pools')
