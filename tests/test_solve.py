import unittest

from fixture.extract import extract
from fixture.solve import solve
from fixture.validate import validate

from .test_validate import example


class TestSolve(unittest.TestCase):
    def test_source(self):
        result = solve(extract())
        self.assertEqual(result["status"], "infeasible")
        self.assertIn("calendar", result["missing"])
        for rule in ("A10", "A11", "A12", "GRID", "VENUE"):
            self.assertTrue(any(x.startswith(rule) for x in result["conflicts"]))
        self.assertNotIn("matches", result)

    def test_unresolved(self):
        s, _ = example()
        s["calendar"] = None
        self.assertEqual(solve(s)["status"], "incomplete")

    def test_impossible(self):
        s, _ = example()
        s["byes"] = {"1": ["A"]}
        self.assertEqual(solve(s)["status"], "infeasible")

    def test_optimise(self):
        s, c = example()
        s["locks"] = [dict(c["matches"][0], status="LOCKED", id="1.1")]
        s["calendar"][0]["lock"] = "1.1"
        result = solve(s)
        self.assertEqual(result["proven"], ["P1", "P2"])
        self.assertEqual(validate(s, result)["status"], "feasible")
        self.assertIn(c["matches"][0], result["matches"])
        self.assertEqual(result["scores"], {"P1": 4, "P2": 4})

    def test_rest(self):
        s, _ = example()
        for slot in s["calendar"][2:4]:
            slot.update(date="2025-02-06", time="Thu 1:40pm")
        self.assertEqual(solve(s)["status"], "infeasible")

    def test_adjacent_objectives(self):
        s, _ = example()
        s["pairs"] = [["A", "C"], ["B", "D"]]
        s["rematch_gap"] = 1
        # Two playing weeks on each side of the bye. Both upper bounds attainable.
        self.assertEqual(solve(s)["scores"], {"P1": 8, "P2": 8})

    def test_unknown_is_not_infeasible(self):
        s, _ = example()
        self.assertEqual(solve(s, 1e-9)["status"], "unknown")
