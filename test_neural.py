import unittest,tempfile
from neural import assess,features,Neural
class NeuralTests(unittest.TestCase):
    def row(self,i):
        return dict(id=i,service="clim_neuve",channel="seo_local",urgency=3 if i%2 else 1,status="won" if i%2 else "lost",contact="private")
    def test_cold_start(self):
        self.assertEqual(assess([self.row(1)])["mode"],"insufficient_data")
    def test_features(self):
        r=self.row(1);x=features(r);r["contact"]="other";self.assertEqual(x,features(r))
    def test_training(self):
        result=assess([self.row(i) for i in range(100)])
        self.assertIn(result["mode"],("experimental","baseline_preferred"))
        self.assertGreaterEqual(result["test_brier"],0)
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            n=Neural(d);self.assertEqual(n.cycle([]),n.cycle([]))
