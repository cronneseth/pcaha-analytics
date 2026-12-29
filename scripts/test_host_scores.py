import unittest
from host_scores import games, results_link, PublicPage


class TestHost(unittest.TestCase):
    def test_table(self):
        p = PublicPage()
        p.feed(
            "<table><tr><th>Game #</th><th>Date</th><th>Home</th><th>Away</th><th>Status</th><th>Home Score</th><th>Away Score</th><th>Division</th></tr><tr><td>G1</td><td>2027-01-02</td><td>Home</td><td>Away</td><td>Final</td><td>2</td><td>4</td><td>U11</td></tr></table>"
        )
        event = ["U11", "Classic", "2027-01-01", "2027-01-03"]
        table = p.tables[0]
        self.assertEqual(list(games(table, {"one": event}))[0][2]["score"], [4, 2])
        self.assertFalse(list(games(table, {"one": event, "two": event})))
        self.assertFalse(list(games(table, {"one": ["U13"] + event[1:]})))
        table[1][4] = "Scheduled"
        self.assertFalse(list(games(table, {"one": event})))

    def test_links(self):
        url = "https://example.org/"
        self.assertEqual(
            results_link(url, "/2027/results", "2027 results"), url + "2027/results"
        )
        for bad in [
            "https://example.net/results",
            "javascript:alert(1)",
            "/players",
            "/results?private=1",
        ]:
            self.assertIsNone(results_link(url, bad, "Results"))


class TestUpcoming(unittest.TestCase):
    def test_january_draw(self):
        table = [
            ['Game #','Date','Time','Division','Away','Home','Away Score','Home Score','Status'],
            ['S1','2027-01-01','1:45 PM','U13','Team A','Team B','','','Scheduled']
        ]
        events = {'one':['U13','Cup','2027-01-01','2027-01-03']}
        rows=list(games(table,events,allow_schedule=True))
        self.assertEqual(rows[0][2]['time'],'1:45 PM')
        self.assertIsNone(rows[0][2]['score'])
        table[1][3]='U15'
        self.assertFalse(list(games(table,events,allow_schedule=True)))
        table[1][3]='U13'
        table[1][-3:]=['2','3','FINAL']
        self.assertEqual(list(games(table,events))[0][2]['score'],[2,3])
