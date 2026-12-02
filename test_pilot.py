import tempfile, unittest
from pathlib import Path
from brain import Brain
from pilot import Pilot, CITIES, OFFERS
class PilotTests(unittest.TestCase):
    def test_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            brain=Brain(str(root/"test.db"))
            brain.set_budget(50000)
            pilot=Pilot(brain,root/"out")
            report=pilot.cycle()
            self.assertEqual(len(report["pages"]),len(CITIES)*len(OFFERS))
            self.assertEqual(report["paid_actions"],0)
            self.assertEqual(brain.snapshot()["used"],0)
            self.assertEqual(len(list((root/"out").glob("*.html"))),len(CITIES)*len(OFFERS))
            self.assertEqual(pilot.report()["campaign_count"],len(CITIES)*len(OFFERS))
            pilot.cycle()
            self.assertEqual(len(list((root/"out").glob("*.html"))),len(CITIES)*len(OFFERS))
