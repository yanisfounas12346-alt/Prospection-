import unittest
from preview import render_page
class PreviewTests(unittest.TestCase):
    def test_selection(self):
        page=render_page("/","service=clim_remplacement","partenariats")
        self.assertIn('value="clim_remplacement" selected',page)
        self.assertIn('source=partenariats',page)
    def test_project(self):
        page=render_page("/projet","service=chauffe_eau_neuf","direct")
        self.assertIn("Nombre d'occupants",page)
        self.assertIn("/call?source=direct",page)
        from preview import CALL_PAGE
        self.assertIn("tel:+33683430120",CALL_PAGE)
    def test_untrusted(self):
        self.assertNotIn("<script>",render_page("/projet","service=%3Cscript%3E","direct"))
