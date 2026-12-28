import unittest
from bc_directory import dates, region
from bc_scores import add_games


class TournamentTests(unittest.TestCase):
    def test_calendar(self):
        for text, start, end in [
            ("Oct 30 - 1", "2026-10-30", "2026-11-01"),
            ("Dec 30 - Jan 2, 2027", "2026-12-30", "2027-01-02"),
            ("Jan 1 - Jan 3, 2027", "2027-01-01", "2027-01-03"),
        ]:
            self.assertEqual(tuple(map(str, dates(text))), (start, end))
        self.assertEqual(region("CASTLEGAR U9 FULL ICE"), "Kootenays")

    def test_public_final(self):
        games = {}
        row = [
            "203131",
            "PGU15CT13",
            "FINAL",
            "Kin Centre - 1",
            ["Terrace", "KC"],
            ["8", "3"],
        ]

        def update():
            add_games([row], "nc-203131", "2026-11-29", games)

        update()
        self.assertEqual(games[row[1]]["score"], [8, 3])
        row[-1] = ["7", "3"]
        update()
        row[-1] = []
        update()
        self.assertEqual(len(games), 1)
        self.assertEqual(games[row[1]]["score"], [7, 3])
        row[2] = "CANCELLED"
        update()
        self.assertFalse(games)
        row[0] = "204464"
        row[2] = "FINAL"
        update()
        self.assertFalse(games)


if __name__ == "__main__":
    unittest.main()
