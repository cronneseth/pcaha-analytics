import datetime as dt
import unittest
from upcoming import generate
from tournament_pages import weekend


class CalendarTests(unittest.TestCase):
    def test_window_changes_and_weekend(self):
        now = dt.datetime(2026,12,28,19,tzinfo=dt.timezone.utc)
        events = {str(i):dict(start=start,end=end,scheduled=True,name='Example',age='U13',place='Victoria')
                  for i,(start,end) in enumerate([('2026-12-27','2026-12-27'),('2026-12-27','2026-12-29'),
                    ('2027-01-01','2027-01-03'),('2027-01-10','2027-01-11'),('2027-01-11','2027-01-12')])}
        scores={'2':{'game':{'score':[1,2]}},'_tables':{'2':{'checked':1}}}
        state,xml=generate(events,scores,{},now)
        self.assertEqual(xml.count(b'<loc>'),3)
        self.assertNotIn(b'lastmod',xml)
        scores['_tables']['2']['checked']=2
        self.assertEqual(generate(events,scores,state,now)[1],xml)
        scores['2']['game']['score']=[2,1]
        new,xml=generate(events,scores,state,now)
        self.assertEqual(xml.count(b'<lastmod>'),1)
        self.assertEqual(generate(events,scores,new,now+dt.timedelta(minutes=30))[1],xml)
        self.assertIn('/tournaments/?weekend=2027-01-01',weekend(events,now.date()))
        self.assertIn('/tournaments/?weekend=2027-01-01',weekend(events,dt.date(2027,1,3)))
