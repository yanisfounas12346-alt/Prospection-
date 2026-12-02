import unittest
from search_campaign import draft,csv_text
class SearchCampaignTests(unittest.TestCase):
    def test_draft(self):
        p=draft()
        self.assertEqual(p["daily_budget_cents"],0)
        self.assertEqual(len(p["groups"]),4)
        self.assertTrue(all(len(h)<=30 for g in p["groups"] for h in g["headlines"]))
        self.assertTrue(all(len(h)<=90 for g in p["groups"] for h in g["descriptions"]))
        self.assertIn("DRAFT_NOT_UPLOADED",csv_text(p))
