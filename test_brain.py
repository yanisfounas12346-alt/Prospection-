import unittest,tempfile
from pathlib import Path
from brain import Brain
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.b=Brain(str(Path(self.tmp.name)/"test.db"))
    def tearDown(self): self.tmp.cleanup()
    def test_budget(self):
        self.b.set_budget(1000)
        i=self.b.reserve("seo_local",800)
        with self.assertRaises(ValueError): self.b.reserve("seo_local",201)
        with self.assertRaises(ValueError): self.b.set_budget(799)
        self.b.settle(i,False)
        self.assertEqual(self.b.snapshot()["used"],0)
    def test_paid(self):
        self.b.set_budget(1000)
        i=self.b.reserve("google_search",100)
        self.b.settle(i,True)
        with self.assertRaises(ValueError): self.b.settle(i,False)
        self.assertEqual(self.b.snapshot()["used"],100)
    def test_lead(self):
        with self.assertRaises(ValueError): self.b.lead("75001","clim_neuve","x",1,"seo_local",True)
        with self.assertRaises(ValueError): self.b.lead("13001","clim_neuve","x",1,"seo_local",False)
        i=self.b.lead("13001","clim_neuve","x",1,"seo_local",True)
        with self.assertRaises(ValueError): self.b.lead("13001","clim_neuve","x",1,"seo_local",True)
        self.b.outcome(i,"won",30000)
        with self.assertRaises(ValueError): self.b.outcome(i,"lost")
        self.assertEqual(self.b.snapshot()["channels"][1]["won"],1)
    def test_plan(self):
        self.assertEqual(self.b.plan()["suggested_cents"],0)
        self.b.set_budget(50000)
        self.assertLessEqual(self.b.plan()["suggested_cents"],2000)
        self.assertEqual(self.b.snapshot()["used"],0)
if __name__=="__main__": unittest.main()
