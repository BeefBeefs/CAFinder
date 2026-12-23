import datetime as dt
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from scripts import scrape

PAGE = "https://claimwatch.org/settlements/no-proof"
DATE = "December 28, 2026"


def card(slug, name, description, badge="No proof needed", date=DATE):
    return (f'<a class="group" href="/settlements/{slug}-settlement">'
            f'<div><span>{date}</span><span>{badge}</span></div>'
            f'<h2>{name}</h2><p>{description}</p></a>')


class ClaimWatchTests(unittest.TestCase):
    def test_links_and_dates_stay_with_each_card(self):
        first = card("wcay-class-action", "WCAY Class Action Settlement",
                     "Separate case description about WCAY and settlement administration.")
        second = card("equifax-credit-report", "Equifax Credit Report Settlement",
                      "Separate case description about Equifax credit report errors.",
                      date="December 29, 2026")
        banner = '<div><h2>Get new claim opportunities by email</h2><p>Free alerts</p></div>'
        entries = scrape.parse_claimwatch(banner + first + banner + second, PAGE)
        self.assertEqual([e["n"] for e in entries], ["WCAY", "Equifax Credit Report"])
        self.assertEqual([e["d"] for e in entries], [dt.date(2026, 12, 28), dt.date(2026, 12, 29)])
        self.assertEqual([e["u"] for e in entries], [
            "https://claimwatch.org/settlements/wcay-class-action-settlement",
            "https://claimwatch.org/settlements/equifax-credit-report-settlement"])
        self.assertIn("WCAY", entries[0]["w"])
        self.assertIn("Equifax", entries[1]["w"])

    def test_incomplete_or_untrusted_cards_never_borrow_next_card(self):
        missing = card("missing", "Missing Settlement", "Missing date", date="Unknown")
        proof = card("proof", "Needs Proof Settlement", "Proof required", badge="Proof needed")
        external = card("external", "External Settlement", "External URL").replace(
            'href="/settlements/', 'href="https://elsewhere.example/settlements/')
        unlinked = '<h2>Fake settlement</h2><span>December 28, 2026</span><span>No proof needed</span>'
        valid = card("last", "Last Settlement", "This case has its own link and valid date.")
        result = scrape.parse_claimwatch(missing + proof + external + unlinked + valid, PAGE)
        self.assertEqual([e["n"] for e in result], ["Last"])
        self.assertTrue(result[0]["u"].endswith("/last-settlement"))

    def test_source_remains_disabled_and_snapshot_is_quarantined(self):
        self.assertNotIn("ClaimWatch", dict(scrape.SOURCES))
        root = Path(__file__).resolve().parents[1]
        snapshot = json.loads((root / "settlements.json").read_text())
        seed = json.loads((root / "data_seed.json").read_text())
        self.assertTrue(snapshot["items"])
        self.assertFalse(any(urlsplit(e.get("u", "")).hostname in ("claimwatch.org", "www.claimwatch.org")
                             for e in snapshot["items"]))
        day = snapshot["generated_at"][:10]
        self.assertTrue(all(e in snapshot["items"] for e in seed if e["d"] >= day))
        self.assertEqual(snapshot["scraped_count"], sum(e not in seed for e in snapshot["items"]))


if __name__ == "__main__":
    unittest.main()
