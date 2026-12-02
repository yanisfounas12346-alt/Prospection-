import tempfile,unittest
from pathlib import Path
from brain import Brain
from calls import Calls
class CallTests(unittest.TestCase):
    def test_funnel(self):
        with tempfile.TemporaryDirectory() as d:
            calls=Calls(Brain(str(Path(d)/"db")))
            i=calls.add("seo_local","clim_neuve")
            with self.assertRaises(ValueError):calls.advance(i,"won",50000)
            calls.advance(i,"qualified");calls.advance(i,"quote");calls.advance(i,"won",50000)
            r=calls.report()
            self.assertEqual(sum(x["calls"] for x in r["channels"]),1)
            self.assertEqual(sum(x["margin"] for x in r["channels"]),50000)
            with self.assertRaises(ValueError):calls.advance(i,"won",50000)
