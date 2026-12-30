"""Render approved club marks independently of team profiles or league ratings."""
import base64
import hashlib
import json
import re
from pathlib import Path
from crests import exact, LOGOS, badge, filename, render


def association(text):
    text = re.sub(r'[-–\s]+', ' ', text.upper().replace('.', '').replace("'", '')).strip()
    if '/' in text or re.search(r'\b(TBD|TBA|WINNER|LOSER)\b', text):
        return ''
    text = re.sub(r'\s+\(\d+\)(?=\s|$)', '', text)
    club = re.split(r'\s+U\d{1,2}(?=\b|[AC]\d)', text)[0]
    return re.sub(r'\s+(MHA|IHA|AHA|HA|MINOR HOCKEY ASSOCIATION)$', '', club).strip()


def export(root):
    folder = root / 'crests'
    folder.mkdir(exist_ok=True)
    paths = {}
    for label, (letters, variant) in exact.items():
        if letters.lower() not in LOGOS:
            continue
        path = folder / filename({'a': label})
        if not path.exists():
            render(letters, variant).save(path)
        paths[association(label)] = '/crests/' + path.name
    marks = json.loads(Path(__file__).with_name('tournament-clubs.json').read_text())
    for name, entry in marks.items():
        data = base64.b64decode(entry['png'], validate=True)
        assert data.startswith(b'\x89PNG\r\n\x1a\n') and len(data) < 250000
        path = folder / ('bc-' + hashlib.sha256(data).hexdigest()[:16] + '.png')
        path.write_bytes(data)
        paths[association(name)] = '/crests/' + path.name
    aliases = {'G Vernon':'Greater Vernon', 'AV':'Alberni Valley', 'Vancouver Thunderbirds':'Vancouver Thunderbird',
               '100 Mile and District':'100 Mile House', 'Ridge-Meadows':'Ridge Meadows',
               'TriCities Female':'Tri Cities Female', 'Greater Victoria Racquet Club':'Victoria Racquet Club',
               'Juan de Fuca Grizzlies':'Juan de Fuca','Oceanside':'Oceanside -',
               'Comox Valley Minor Hockey':'Comox Valley','Kelowna Minor Hockey':'Kelowna',
               'Kerry Park Islanders':'Kerry Park','Vernon':'Greater Vernon'}
    for alias, label in aliases.items():
        if association(label) in paths:
            paths[association(alias)] = paths[association(label)]
    paths.pop('',None)
    (root / 'association-crests.json').write_text(json.dumps(paths,sort_keys=True))
    print('Verified tournament club artwork',len(set(paths.values())), 'marks')
    return paths


def mark(paths, name, team, size):
    src = paths.get(association(name))
    if not src:
        return badge(team, size) if team else ''
    return (f'<img alt="" loading="lazy" width="{size}" height="{size}" '
            f'style="object-fit:contain;vertical-align:middle;margin-right:7px" src="{src}">')
