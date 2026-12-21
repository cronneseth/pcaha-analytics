"""Preflight checks for the Vancouver Monday issue."""
import datetime as dt
import json
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('America/Vancouver')
DIVS = ('u11','u13','u15','u17','u18')

def verify(data, index, monday, now):
    start = dt.datetime.combine(monday, dt.time.min, ZONE)
    updated, built = (dt.datetime.fromisoformat(index[k].replace('Z','+00:00')) for k in ('dataUpdated','built'))
    if not start <= updated <= built <= now + dt.timedelta(minutes=5):
        raise ValueError('Monday delivery paused until a post-weekend score refresh is published')
    since = (monday-dt.timedelta(days=2)).isoformat()
    end = monday.isoformat()
    count = 0
    for div in DIVS:
        d = json.loads((Path(data)/(div+'.json')).read_text())
        if d['div'].lower()!=div or not d['teams'] or not d['review']['games']:
            raise ValueError(f'Incomplete {div} feed')
        if any(g['d'] < end for g in d['upcoming']):
            raise ValueError(f'Past games still marked upcoming in {div}')
        expected = Counter(tuple(g[:5]) for g in d['review']['games'] if since<=g[0]<end)
        home, away = Counter(), Counter()
        for tid,t in d['teams'].items():
            for g in t['log']:
                if g['k']!='League' or not since<=g['d']<end:continue
                if g['h']:home[g['d'],int(tid),g['o'],g['gf'],g['ga']]+=1
                else:away[g['d'],g['o'],int(tid),g['ga'],g['gf']]+=1
        if home != expected or away != expected:
            raise ValueError(f'Weekend results and team records disagree in {div}')
        count += sum(expected.values())
    print(f'Checked {count} weekend finals against both teams, snapshot {updated.isoformat()}')

def accepted(brevo,monday,now):
    # Look back through this issue, including a delayed scheduled run after midnight.
    seen=set()
    offset=0
    while True:
        page=brevo(f'/smtp/statistics/events?startDate={monday}&endDate={now.astimezone(dt.timezone.utc).date()}&limit=500&offset={offset}')
        rows=page.get('events',[])
        for event in rows:
            if event.get("event")!="requests":continue
            when=dt.datetime.fromisoformat(event['date'].replace('Z','+00:00')).astimezone(ZONE)
            if when.date()<monday:continue
            recipient=event['email'].lower()
            tags=event.get('tags') or []
            if isinstance(tags,str):tags=[tags]
            for tag in tags:seen.add((recipient,tag))
            if event.get('tag'):seen.add((recipient,event['tag']))
            if not tags and not event.get('tag'):
                seen.add((recipient,event.get('subject','').partition(':')[0]))
        if len(rows)<500:return seen
        offset+=len(rows)
