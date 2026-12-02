import unittest
from traffic import Traffic
from site_monitor import validate
class MonitorTests(unittest.TestCase):
    def test_validate(self):
        t=Traffic();t.record("/call?source=seo_local")
        self.assertEqual(validate(t.report())["seo_local"]["call_intents"],1)
    def test_reject(self):
        d=Traffic().report();d["channels"]["direct"]["page_requests"]=-1
        with self.assertRaises(ValueError):validate(d)
