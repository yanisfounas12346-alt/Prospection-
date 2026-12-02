import unittest
from readiness import report
from types import SimpleNamespace
class ReadinessTests(unittest.TestCase):
    def test_no_evidence(self):
        off=SimpleNamespace(ready=lambda:False,report=lambda:{},error="")
        p=SimpleNamespace(sync=off,mail=off,ads=off)
        r=report(p,{"channels":[{"won":0,"lost":0,"cost":0,"margin":0}]})
        self.assertFalse(r["spending_enabled"])
        self.assertEqual(r["profitability"],"non démontrée")
