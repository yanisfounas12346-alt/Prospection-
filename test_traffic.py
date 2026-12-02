import unittest
from traffic import Traffic,links,source
class TrafficTests(unittest.TestCase):
    def test_attribution(self):
        t=Traffic()
        t.record("/?source=partenariats")
        t.record("/projet?source=partenariats")
        t.record("/?source=unknown")
        t.record("/health")
        self.assertEqual(t.report()["channels"]["partenariats"],{"page_requests":1,"project_requests":1})
        self.assertEqual(t.report()["channels"]["direct"]["page_requests"],1)
        self.assertEqual(source(links()["seo_local"]),"seo_local")
