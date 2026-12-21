import json
import unittest
from pathlib import Path

from fixture.extract import extract
from fixture.spec import DS, MCG, grounds
from fixture.validate import validate


def game(r, h, a, v=MCG, d=None, time=None):
    return {"round": r, "home": h, "away": a, "venue": v, "date": d, "time": time}


def example():
    """Four fictional clubs, one double-up each and a shared midseason bye."""
    teams = {
        t: {
            "state": "SA",
            "primary": t,
            "secondary": [],
            "regular": [o],
            "assigned": [],
            "conditional": [],
        }
        for t, o in zip("ABCD", "BADC")
    }
    slots = [
        {"round": r, "date": f"2025-02-{d:02}", "time": "Sat 1:40pm"}
        for r, d in [(1, 1), (2, 8), (4, 15), (5, 22)]
        for _ in range(2)
    ]
    s = {
        "rounds": 5,
        "homes": 2,
        "byes_per_team": 1,
        "bye_boundary": 3,
        "doubles": 1,
        "rematch_gap": 4,
        "days_off": 5,
        "teams": teams,
        "venues": {t: {"state": "SA"} for t in teams},
        "pairs": [["A", "B"], ["C", "D"]],
        "gather": [],
        "gather_round": None,
        "quotas": [],
        "restrictions": [],
        "locks": [],
        "patterns": {},
        "byes": {},
        "bye_choices": [],
        "trips": {},
        "calendar": slots,
        "policy": {
            "a4": "opponent",
            "mcg": "both",
            "conditional": "listed",
            "sharing": "strict",
            "preferences": "adjacent-counts",
            "times": "fixed",
        },
    }
    matches = [
        dict(slot, home=h, away=a, venue=h)
        for slot, (h, a) in zip(slots, ["AB", "CD", "AC", "BD", "DA", "CB", "BA", "DC"])
    ]
    return s, {"matches": matches, "byes": [{"team": t, "round": 3} for t in teams]}


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.s = extract()

    def rules(self, games, byes=()):
        result = validate(
            self.s,
            {"matches": games, "byes": [{"round": r, "team": t} for r, t in byes]},
        )
        return {e["rule"] for e in result["errors"]}

    def test_snapshot(self):
        self.assertEqual(self.s, json.loads(Path("season.json").read_text()))
        self.assertEqual(len(self.s["locks"]), 82)
        self.assertEqual(len(self.s["rules"]), 16)
        self.assertEqual(len(self.s["teams"]), 19)
        for team in self.s["teams"].values():
            for v in [team["primary"], *team["secondary"]]:
                self.assertIn(v, self.s["venues"])

    def test_inputs(self):
        s, c = example()
        self.assertEqual(validate(s, c)["status"], "feasible")
        self.assertEqual(
            validate(s, {"matches": [], "byes": []})["status"], "incomplete"
        )
        self.assertIn("INPUT", self.rules([None, {}, game(1, "Sydney", "Sydney")]))
        self.assertIn("GRID", self.rules([], [(1, "Sydney")] * 2))

    def test_allocation_and_byes(self):
        for r, rule in [(1, "A9"), (5, "A8")]:
            s, c = example()
            for g in c["matches"]:
                if g["round"] == r:
                    g["round"] = 3
            for b in c["byes"]:
                b["round"] = r
            self.assertIn(rule, {e["rule"] for e in validate(s, c)["errors"]})
        self.assertTrue(
            {"A1", "A7"} <= self.rules([], [(r, "Sydney") for r in (1, 3, 8, 15)])
        )

    def test_streaks(self):
        opponents = ["Adelaide", "Sydney", "Brisbane", "Gold Coast"]
        away = [
            game(r, t, "Richmond", self.s["teams"][t]["primary"])
            for r, t in zip((1, 2, 3, 5), opponents)
        ]
        self.assertTrue({"A2", "A4", "A5"} <= self.rules(away, [(4, "Richmond")]))
        self.assertIn(
            "HOME",
            self.rules([game(i + 1, "Richmond", t) for i, t in enumerate(opponents)]),
        )
        travel = [
            game(i + 1, t, "Fremantle")
            for i, t in enumerate(("Richmond", "Melbourne", "Hawthorn"))
        ]
        self.assertIn("A3", self.rules(travel))
        travel[-1]["round"] = 4
        self.assertNotIn("A3", self.rules(travel, [(3, "Fremantle")]))
        self.assertIn(
            "A6",
            self.rules(
                [game(1, "Fremantle", "Carlton"), game(2, "West Coast", "Carlton")]
            ),
        )

    def test_gather(self):
        matches = [
            game(5, "Adelaide", "Richmond", "Adelaide Oval"),
            game(6, "Richmond", "Sydney", "Norwood Oval"),
            game(7, "Brisbane", "Richmond", "Gabba"),
        ]
        self.assertTrue({"A4", "A5"} <= self.rules(matches))
        self.assertFalse(grounds(self.s, 6, "Sydney", "Richmond"))
        self.assertNotIn(MCG, grounds(self.s, 6, "Richmond", "Sydney"))

    def test_opponents(self):
        s, c = example()
        s["teams"]["A"]["regular"] = ["C"]
        self.assertIn("A10", {e["rule"] for e in validate(s, c)["errors"]})
        self.assertTrue(
            {"A11", "A12"}
            <= self.rules([game(r, "Geelong", "Essendon") for r in (1, 5)])
        )
        self.assertNotIn(
            "A11", self.rules([game(r, "Geelong", "Essendon") for r in (1, 6)])
        )

    def test_dates(self):
        games = [
            game(1, "Richmond", "Adelaide", MCG, "2025-02-01"),
            game(2, "Melbourne", "Adelaide", MCG, "2025-02-06"),
        ]
        self.assertIn("A13", self.rules(games))
        games[1]["date"] = "2025-02-07"
        self.assertNotIn("A13", self.rules(games))
        games[1]["date"] = "2025-02-01"
        self.assertIn("A14", self.rules(games))
        games[1]["date"] = "2025-02-30"
        self.assertIn("INPUT", self.rules(games))

    def test_venues(self):
        for h, a, v in [
            ("Carlton", "Melbourne", DS),
            ("Collingwood", "Hawthorn", DS),
            ("Brisbane", "Sydney", MCG),
        ]:
            self.assertIn("VENUE", self.rules([game(19, h, a, v)]))
        self.assertIn(
            "QUOTA",
            self.rules(
                [
                    game(r, "Collingwood", a, DS)
                    for r, a in enumerate(["Sydney", "Adelaide", "Brisbane"], 1)
                ]
            ),
        )
        self.assertIn(
            "RESTRICTED",
            self.rules([game(22, "Western Bulldogs", "Sydney", "Eureka Stadium")]),
        )
        self.assertIn(
            "VENUE", self.rules([game(11, "Gold Coast", "Carlton", "Carrara Stadium")])
        )
        self.assertIn(
            "SHARING",
            self.rules(
                [
                    game(
                        1, "Western Bulldogs", "Sydney", "Eureka Stadium", "2025-02-01"
                    ),
                    game(1, "Carlton", "Adelaide", DS, "2025-02-01"),
                ]
            ),
        )

    def test_locks(self):
        self.assertIn(
            "LOCK", self.rules([game(1, "Carlton", "Richmond", time="Fri 7:40pm")])
        )
        self.assertNotIn(
            "LOCK", self.rules([game(1, "Hawthorn", "Essendon", time="Fri 7:40pm")])
        )
        self.assertIn("PATTERN", self.rules([game(1, "Fremantle", "Adelaide")]))
        self.assertIn("BYE", self.rules([game(9, "Essendon", "Adelaide")]))

    def test_incomplete_broadcast(self):
        s, c = example()
        s["locks"] = [dict(c["matches"][0], status="LOCKED", id="1.1")]
        s["calendar"][0]["lock"] = "1.1"
        for key in ("date", "time", "venue"):
            del c["matches"][0][key]
        self.assertEqual(validate(s, c)["status"], "incomplete")

    def test_broadcast_multiplicity(self):
        s, c = example()
        s["calendar"][1]["time"] = "Sat 4:40pm"
        self.assertIn("SLOT", {e["rule"] for e in validate(s, c)["errors"]})

    def test_tour_boundary_and_bye_choice(self):
        s, c = example()
        s["bye_choices"] = [{"round": 3, "teams": ["A", "B"], "count": 1}]
        self.assertIn("BYE", {e["rule"] for e in validate(s, c)["errors"]})
        games = [game(r, "Hawthorn", "Adelaide") for r in range(1, 28)]
        byes = [
            (r, t)
            for r in range(1, 28)
            for t in self.s["teams"]
            if t not in {"Hawthorn", "Adelaide"}
        ]
        self.assertIn("TRIP", self.rules(games, byes))
