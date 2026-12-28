import unittest
from bc_approved import extract, DIRECTORY


class Approvals(unittest.TestCase):
    def test_host_dates_and_scope(self):
        row = dict(
            id="4516",
            season="2026-2027",
            status="Approved",
            startDate="2027-01-09",
            endDate="2026-01-10",
            district="North Central",
            nameOfAssociation="Mackenzie Minor Hockey Association",
            division="U11",
            tournamentTitle="Mackenzie U11 Hockey Tournament",
            contactPhone="PRIVATE",
        )
        events = extract([row, row])
        self.assertEqual(len(events), 1)
        self.assertEqual(events["bc-4516"][3], "2027-01-10")
        self.assertNotIn("PRIVATE", str(events))
        self.assertFalse(
            extract(
                [
                    dict(row, status="Cancelled"),
                    dict(row, nameOfAssociation="Hockey Yukon"),
                ]
            )
        )
        new = dict(row, id="9900", endDate="2027-01-10", website="javascript:alert(1)")
        self.assertEqual(extract([new])["bc-9900"][4], DIRECTORY)


if __name__ == "__main__":
    unittest.main()
