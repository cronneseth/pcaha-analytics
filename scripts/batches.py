"""Convert local batch JSON from pcaha-game-stats into ephemeral game rows."""
import json, csv, tempfile
from pathlib import Path
from contextlib import contextmanager
from collections import Counter

def records(blob):
    if isinstance(blob,list):
        for x in blob:
            if isinstance(x,dict):yield from records(x)
    elif isinstance(blob,dict):
        if 'id' in blob and 'p' in blob:
            yield blob
        elif 'games' in blob:yield from records(blob['games'])
        elif all(str(k).isdigit() for k in blob):
            yield from records(list(blob.values()))

def convert(g):
    home=g.get('h') or g.get('home')
    away=g.get('a') or g.get('away')
    if not all(isinstance(t,str) and t.strip() for t in (home,away)):raise ValueError()
    if not isinstance(g['p'],list) or not g['p']:raise ValueError()
    for side,num,pos,goals,assists,pim in g['p']:
        if side not in ('a','h') or not all(type(v)==int and v>=0 for v in (goals,assists,pim)):raise ValueError()
        team,opp=(home,away) if side=='h' else (away,home)
        yield [g['id'],g.get('n',''),g['d'],team,side,opp,num,pos,goals,assists,goals+assists,pim]

@contextmanager
def game_source(source):
    p=Path(source)
    if p.suffix.lower()=='.csv':
        yield p
        return
    files=sorted(p.rglob('*.json')) if p.is_dir() else [p]
    report=Counter();unique={};excluded=set()
    for file in files:
        if file.name in ('index.json','status.json','package-lock.json','package.json'):continue
        blob=json.loads(file.read_text(encoding='utf-8-sig'))
        for game in records(blob):
            report['seen']+=1
            gid=str(game['id'])
            if game.get('w') or game.get('warnings'):
                report['warned']+=1;excluded.add(gid);continue
            try:rows=sorted(convert(game),key=str)
            except (ValueError,KeyError,TypeError):
                report['invalid']+=1;excluded.add(gid);continue
            if gid in unique and rows!=unique[gid]:
                excluded.add(gid);report['conflicts']+=1
            unique[gid]=rows
    if not report['seen']:raise ValueError('No recognized game batches. Check file selection and schema.')
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'player_games.csv'
        with target.open('w',newline='') as f:
            out=csv.writer(f);out.writerow('game_id game_number date team side opponent jersey pos goals assists points pim'.split())
            for gid,rows in unique.items():
                if gid not in excluded:out.writerows(rows);report['candidates']+=1
        print('JSON import',dict(report))
        yield target
