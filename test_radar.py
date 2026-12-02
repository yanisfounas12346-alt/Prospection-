import unittest,tempfile
from radar import Radar,rank,GEO
class RadarTests(unittest.TestCase):
    def test_rank(self):
        c=[{"nom":"A","code":"a","population":1000},{"nom":"B","code":"b","population":1000}]
        self.assertEqual(rank(c,{"a":38,"b":20})[0]["code"],"a")
    def test_refresh(self):
        with tempfile.TemporaryDirectory() as root:
            def fake(url):
                if url==GEO:return [{"nom":"A","code":"a","population":1000,"centre":{"coordinates":[5,43]}}]
                return {"daily":{"temperature_2m_max":[25,27,30]}}
            r=Radar(root,fake)
            self.assertEqual(r.refresh()["weather_count"],1)
            self.assertEqual(r.report()["ranking"][0]["temperature_max"],30)
    def test_offline(self):
        with tempfile.TemporaryDirectory() as root:
            def fail(url):raise OSError("offline")
            r=Radar(root,fail)
            self.assertEqual(r.refresh(),{})
            self.assertEqual(r.error,"offline")
