import unittest
from strategy import candidates,validate
class StrategyTests(unittest.TestCase):
    def test_budget(self):
        rows=candidates(["Marseille","Aubagne"],[],1234)
        self.assertEqual(sum(r["proposed_cents"] for r in rows),1234)
        self.assertTrue(all(r["status"]=="draft" for r in rows))
    def test_zero(self):
        self.assertEqual(sum(r["proposed_cents"] for r in candidates(["Marseille"],[],0)),0)
    def test_validation(self):
        self.assertEqual(validate([{"city":"Paris","service":"clim_neuve","channel":"seo_local","angle":"test"}],["Marseille"]),[])
        rows=validate([{"city":"Marseille","service":"clim_neuve","channel":"seo_local","angle":"devis"}],["Marseille"])
        self.assertEqual(rows[0]["proposed_cents"],0)
