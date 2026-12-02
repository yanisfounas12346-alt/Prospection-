import unittest
from evolution import evolve
class EvolutionTests(unittest.TestCase):
    def test_budget(self):
        s=dict(cap=1234,used=0,channels=[])
        r=evolve(s)
        self.assertEqual(sum(x["cents"] for x in r["allocations"]),1234)
        self.assertGreaterEqual(r["fitness"],r["initial_fitness"])
    def test_exhausted(self):
        self.assertEqual(evolve(dict(cap=100,used=200,channels=[]))["proposed_cents"],0)
