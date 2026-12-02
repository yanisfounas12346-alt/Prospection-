import unittest,tempfile
from pathlib import Path
from brain import Brain
from performance import record_costs,decisions
class PerformanceTests(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            b=Brain(str(Path(d)/"test.db"));b.set_budget(1000)
            csv="reference,date,channel,cost_eur\na,2025-01-01,google_search,12.00"
            self.assertEqual(record_costs(b,csv),1)
            self.assertEqual(record_costs(b,csv),0)
            self.assertEqual(b.snapshot()["used"],1200)
            self.assertEqual(b.plan()["suggested_cents"],0)
            self.assertEqual(decisions(b.snapshot())[0]["action"],"stop_budget")
            with self.assertRaises(ValueError):record_costs(b,csv.replace("12.00","13.00"))
    def test_no_data(self):
        s=dict(cap=1000,used=0,channels=[dict(channel="google_search",won=0,lost=0,cost=0,margin=0)])
        self.assertEqual(decisions(s)[0]["action"],"collect_data")
