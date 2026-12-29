import unittest

from discover_score_links import SOURCES, candidates, match, safe


class TestScoreLinks(unittest.TestCase):
    def test_sources(self):
        self.assertGreaterEqual(len(SOURCES), 256)
        for url in SOURCES.values():
            self.assertEqual(safe(url, url), url)

    def test_division_and_registration(self):
        page = "https://example.org/tournaments/"
        links = candidates(
            page,
            [
                ("/results-u13", "U13 standings"),
                ("/results-u11", "U11 standings"),
                ("/registration", "Register for tournament"),
                ("/scores?token=private", "Scores"),
                ("/results/2025", "Results"),
                ("/league", "Standings"),
                ("/player-stats", "Player stats"),
            ],
        )
        event = ["U13", "Bears · Winter Cup", "2027-02-05", "2027-02-07"]
        self.assertEqual(match(event, links, True), ["https://example.org/results-u13"])

    def test_private_or_invalid_url(self):
        for href in (
            "javascript:alert(1)",
            "https://user@site.ca/scores",
            "/private?key=abc",
            "mailto:scores@example.com",
        ):
            self.assertFalse(safe("https://example.org/", href))
