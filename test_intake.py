import unittest,tempfile
from pathlib import Path
from brain import Brain
from intake import receive, normalize_contact, authorized, landing
class IntakeTests(unittest.TestCase):
    def test_contacts(self):
        self.assertEqual(normalize_contact("06 12 34 56 78"),"+33612345678")
        self.assertEqual(normalize_contact("A@EXAMPLE.COM"),"a@example.com")
        with self.assertRaises(ValueError):normalize_contact("no")
    def test_receive(self):
        with tempfile.TemporaryDirectory() as d:
            b=Brain(str(Path(d)/"db"))
            data=dict(postal="13001",service="clim_neuve",contact="a@example.com",consent=True,channel="google_search")
            i=receive(b,data)
            self.assertEqual(b.snapshot()["leads"][0]["id"],i)
            self.assertEqual(b.snapshot()["leads"][0]["channel"],"google_search")
            with self.assertRaises(ValueError):receive(b,data)
            with self.assertRaises(ValueError):receive(b,{**data,"consent":False})
    def test_auth(self):
        self.assertFalse(authorized("Bearer x","x"))
        self.assertTrue(authorized("Bearer "+"a"*32,"a"*32))
        self.assertFalse(authorized("Bearer "+"b"*32,"a"*32))
    def test_escape(self):
        self.assertNotIn("<script>",landing("token",message="<script>"))
