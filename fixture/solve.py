"""Select one legal assignment per active broadcast, then optimise P1 and P2."""

from itertools import permutations

from ortools.sat.python import cp_model

from .rules import constraints
from .spec import fits, grounds, inspect, vic
from .validate import validate


def build(s):
    model = cp_model.CpModel()
    games = []
    rounds = range(1, s["rounds"] + 1)
    bye = {
        (t, r): model.new_bool_var(f"bye {t} {r}") for t in s["teams"] for r in rounds
    }
    locks = {x["id"]: x for x in s["locks"]}
    for slot in s["calendar"]:
        r = slot["round"]
        x = locks.get(slot.get("lock"))
        options = []
        for h, a in permutations(s["teams"], 2):
            for v in sorted(grounds(s, r, h, a)):
                if x and not fits(s, x, h, a, v):
                    continue
                z = model.new_bool_var("")
                options.append(z)
                games.append(
                    (
                        {
                            "round": r,
                            "date": slot["date"],
                            "time": slot["time"],
                            "home": h,
                            "away": a,
                            "venue": v,
                        },
                        z,
                    )
                )
        model.add_exactly_one(options)

    def bound(rule, label, value, lo, hi):
        if lo == hi:
            model.add(value == lo)
        else:
            if lo is not None:
                model.add(value >= lo)
            if hi is not None:
                model.add(value <= hi)

    H, A = constraints(s, games, bye, bound)

    def opposite(k, j):
        # Each role sum is binary by GRID. A bye earns no point.
        points = []
        for u, v in ((H[k], A[j]), (A[k], H[j])):
            z = model.new_bool_var("")
            model.add(z <= u)
            model.add(z <= v)
            model.add(z >= u + v - 1)
            points.append(z)
        return sum(points)

    p1 = sum(opposite((a, r), (b, r)) for a, b in s["pairs"] for r in rounds)
    p2 = sum(
        opposite((t, r - 1), (t, r))
        for t in s["teams"]
        if not vic(s, t)
        for r in rounds
        if r > 1
    )
    return model, games, bye, {"P1": p1, "P2": p2}


def solve(s, seconds=60):
    missing, conflicts = inspect(s)
    if missing or conflicts:
        return {
            "status": "infeasible" if conflicts else "incomplete",
            "missing": missing,
            "conflicts": conflicts,
        }
    model, games, bye, objectives = build(s)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = 4
    incumbent = None
    proven = []
    for key, objective in objectives.items():
        model.maximize(objective)
        status = solver.solve(model)
        if status == cp_model.UNKNOWN:
            return incumbent or {"status": "unknown", "reason": "Search limit reached"}
        if status == cp_model.INFEASIBLE and not incumbent:
            return {
                "status": "infeasible",
                "conflicts": ["CP-SAT proved no valid assignment"],
            }
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError(solver.response_stats())
        candidate = {
            "matches": [g for g, z in games if solver.value(z)],
            "byes": [
                {"round": r, "team": t} for (t, r), z in bye.items() if solver.value(z)
            ],
        }
        report = validate(s, candidate)
        if report["status"] != "feasible":
            raise RuntimeError(f"Export failed validation: {report}")
        if status == cp_model.OPTIMAL:
            proven.append(key)
        incumbent = dict(
            **candidate,
            status="feasible",
            scores={k: solver.value(v) for k, v in objectives.items()},
            proven=list(proven),
            validation=report,
        )
        if status != cp_model.OPTIMAL:
            break
        model.add(objective == solver.value(objective))
    return incumbent
