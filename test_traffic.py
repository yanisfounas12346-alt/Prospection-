import unittest
from traffic import Traffic,links,source
class TrafficTests(unittest.TestCase):
    def test_attribution(self):
        t=Traffic()
        t.record("/?source=partenariats")
        t.record("/projet?source=partenariats")
        t.record("/?source=unknown")
        t.record("/health")
        self.assertEqual(t.report()["channels"]["partenariats"],{"page_requests":1,"project_requests":1,"call_intents":0})
        self.assertEqual(t.report()["channels"]["direct"]["page_requests"],1)
        self.assertEqual(source(links()["seo_local"]),"seo_local")

    def test_call_intent(self):
        t=Traffic()
        t.record("/call?source=seo_local")
        self.assertEqual(t.report()["channels"]["seo_local"]["call_intents"],1)
