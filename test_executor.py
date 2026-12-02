import unittest,tempfile
from pathlib import Path
from brain import Brain
from executor import Executor
class ExecutorTests(unittest.TestCase):
    def test_queue(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);b=Brain(str(root/"db"));b.set_budget(1000)
            e=Executor(b,root/"actions")
            x=dict(city="Marseille",service="clim_neuve",channel="google_search",angle="devis",proposed_cents=1000)
            e.enqueue([x,x]);self.assertEqual(len(e.list()),1)
            e.cycle();self.assertEqual(e.list()[0]["state"],"brief_ready")
            self.assertEqual(b.snapshot()["used"],0)
            self.assertEqual(len(list((root/"actions").glob("*.json"))),1)
            e.cancel(e.list()[0]["id"]);e.enqueue([x]);self.assertEqual(e.list()[0]["state"],"cancelled")
