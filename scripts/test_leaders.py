"""Regression checks for league-only enrichment and forecast isolation."""
import json
import tempfile
import unittest
from pathlib import Path
from leaders import enrich, audit

class LeagueStats(unittest.TestCase):
    def test_only_matched_league_games(self):
        teams = {str(i):dict(id=i,n=name,rg='local',log=[]) for i,name in [(1,'Home'),(2,'Away')]}
        data = dict(teams=teams,schedules={'1':dict(t='League'),'2':dict(t='Tournament')},track=[],upcoming=[dict(ph=42)])
        games=[]
        for i,kind in enumerate(['League','Placement','Tournament','Exhibition','League','League'],1):
            day=f'2026-11-0{i}'
            for side in [1,2]:
                teams[str(side)]['log'].append(dict(g=i,d=day,k=kind,h=side==1,o=3-side,
                    s=2 if i==6 else 1,gf=int(side==1),ga=int(side==2)))
            games.append(dict(id=i,d=day,h='Home',a='Away',p=[['h',12,'F',int(i!=5),0,0],['a',7,'D',0,0,2]]))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'u13.json'
            path.write_text(json.dumps(data))
            src=Path(tmp)/'stats.json'
            src.write_text(json.dumps(games+[games[0]]))
            enrich(tmp,src)
            got=json.loads(path.read_text())
            self.assertEqual(got['teams']['1']['leaders']['rows'],[[12,1,1,0,1,0]])
            self.assertEqual(got['teams']['2']['leaders']['pim'],2)
            self.assertEqual(got['upcoming'],data['upcoming'])

    def test_future_and_same_day_excluded(self):
        d=dict(schedules={'1':dict(t='League')},track=[dict(src='p',s=1,d='2026-12-05',h=1,a=2,
               ph=45,pt=10,pa=45,hs=1,**{'as':0})],teams={})
        f={}
        for i in (1,2):
            d['teams'][str(i)]=dict(log=[dict(g=g,k='League',d=f'2026-12-0{g}') for g in range(1,7)])
            for g in range(1,7):f[g,'u13:'+str(i)]=(1,2,3)
        self.assertEqual(audit({'u13':d},f)['eligible'],0)
