import unittest
from mail_radar import parse_message
class MailTests(unittest.TestCase):
    def raw(self,consent="yes",postal="13001"):
        return ("Subject: France Clim - Demande de devis\r\nContent-Type: text/plain; charset=utf-8\r\n\r\npostal: "+postal+"\nservice: clim_neuve\ncontact: test@example.com\nurgency: 2\nconsent: "+consent).encode()
    def test_valid(self):
        self.assertEqual(parse_message(self.raw())["channel"],"plateformes")
    def test_reject(self):
        self.assertIsNone(parse_message(self.raw("no")))
        self.assertIsNone(parse_message(self.raw(postal="75001")))
        self.assertIsNone(parse_message(b"Subject: other\r\n\r\nhello"))
