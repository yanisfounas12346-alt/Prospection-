import unittest,tempfile
from pathlib import Path
from gateway import Queue
from brain import Brain
class GatewayTests(unittest.TestCase):
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(str(Path(d)/"q.db"));b=Brain(str(Path(d)/"b.db"))
            data=dict(postal="13001",service="clim_neuve",channel="google_search",urgency=2,contact="a@example.com",consent=True)
            i=q.submit(data)
            row=q.pending()[0]
            self.assertTrue(b.import_gateway(i,row["data"]))
            self.assertFalse(b.import_gateway(i,row["data"]))
            self.assertEqual(len(b.snapshot()["leads"]),1)
            q.ack(i)
            self.assertEqual(q.pending(),[])
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(str(Path(d)/"q.db"))
            with self.assertRaises(ValueError):q.submit(dict(postal="75001",service="clim_neuve",contact="a@example.com",consent=True))
