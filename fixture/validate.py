"""Validate complete schedules or report known failures in partial ones."""

from collections import Counter

from .rules import constraints
from .spec import day, fits, grounds, inspect


def distinct_matches(rows, games, accepts):
    """Maximum bipartite matching so simultaneous broadcasts cannot reuse a game."""
    used = {}

    def assign(i, seen):
        for j, g in enumerate(games):
            if j in seen or not accepts(rows[i], g):
                continue
            seen.add(j)
            if j not in used or assign(used[j], seen):
                used[j] = i
                return True
        return False

    return [x for i, x in enumerate(rows) if not assign(i, set())]


def validate(s, candidate):
    missing, conflicts = inspect(s)
    errors = []

    def fail(rule, message):
        errors.append({"rule": rule, "message": message})

    teams = s["teams"]
    bye = {(t, r): 0 for t in teams for r in range(1, s["rounds"] + 1)}
    seen = Counter()
    games = []
    if not isinstance(candidate, dict):
        fail("INPUT", "Expected a JSON object")
        candidate = {}
    for kind in ("matches", "byes"):
        rows = candidate.get(kind)
        if not isinstance(rows, list):
            fail("INPUT", kind + " must be a list")
            continue
        for i, g in enumerate(rows):
            label = f"{kind}[{i}]"
            if (
                not isinstance(g, dict)
                or type(g.get("round")) != int
                or not 1 <= g["round"] <= s["rounds"]
            ):
                fail("INPUT", label + " invalid round")
                continue
            r = g["round"]
            names = [
                g.get(k) for k in (("home", "away") if kind == "matches" else ("team",))
            ]
            if any(not isinstance(t, str) or t not in teams for t in names) or len(
                set(names)
            ) != len(names):
                fail("INPUT", label + " invalid team(s)")
                continue
            for t in names:
                seen[t, r] += 1
            if kind == "byes":
                bye[names[0], r] += 1
                continue
            h, a = names
            label = f"R{r} {h} vs {a}"
            v = g.get("venue")
            if not v:
                missing.append(label + " venue")
                v = None
            elif not isinstance(v, str) or v not in s["venues"]:
                fail("INPUT", label + " unknown venue")
                v = None
            if v and v not in grounds(s, r, h, a):
                fail("VENUE", f"{label} cannot play at {v}")
            for x in s["restrictions"]:
                if h == x["home"] and r in x["rounds"] and a not in x["opponents"]:
                    fail("RESTRICTED", label + " ineligible visitor")
            if not g.get("date"):
                missing.append(label + " date")
            elif not day(g["date"]):
                fail("INPUT", label + " invalid date")
            if not g.get("time"):
                missing.append(label + " broadcast time")
            elif not isinstance(g["time"], str) or (
                day(g.get("date"))
                and not g["time"].startswith(day(g["date"]).strftime("%a") + " ")
            ):
                fail("SLOT", label + " wrong weekday")
            games.append(dict(g, venue=v))
    complete = all(seen[k] for k in bye)
    if not complete:
        missing.append(f"GRID {len(bye) - len(seen)} team-rounds missing")

    def check(rule, label, value, lo, hi):
        if (hi is not None and value > hi) or (
            lo is not None
            and value < lo
            and complete
            and not (rule == "QUOTA" and any(not g["venue"] for g in games))
        ):
            fail(
                rule,
                f"{label}: got {value}, expected {lo if lo is not None else '*'}..{hi if hi is not None else '*'}",
            )

    constraints(s, [(g, 1) for g in games], bye, check)
    if not complete:
        for t in teams:
            resting = [r for team, r in bye if t == team and bye[t, r]]
            if len(resting) == s["byes_per_team"] and resting:
                if min(resting) > s["bye_boundary"]:
                    fail("A8", f"{t} first bye R{min(resting)}")
                if max(resting) < s["bye_boundary"]:
                    fail("A9", f"{t} last bye R{max(resting)}")
    for t, pattern in s["patterns"].items():
        for r, side in enumerate(pattern, 1):
            if (
                not complete
                and seen[t, r]
                and not (
                    bye[t, r]
                    if side == "BYE"
                    else any(
                        g["round"] == r and g["home" if side == "H" else "away"] == t
                        for g in games
                    )
                )
            ):
                fail("PATTERN", f"{t} R{r} must be {side}")
    for r, names in s["byes"].items():
        for t in names:
            if not complete and seen[t, int(r)] and not bye[t, int(r)]:
                fail("BYE", f"{t} R{r} must rest")
    locks = {x["id"]: x for x in s["locks"] if x["status"] != "NOT LOCKED"}

    def accepts(x, g):
        if g["round"] != x["round"] or not fits(s, x, g["home"], g["away"], g["venue"]):
            return False
        return x["status"] == "NOT LOCKED" or (
            (not g.get("time") or g["time"] == x["time"])
            and (not x.get("date") or not g.get("date") or g["date"] == x["date"])
        )

    for x in distinct_matches(s["locks"], games, accepts):
        if complete or any(seen[t, x["round"]] for t in (x["home"], x["away"]) if t):
            fail(
                "LOCK", f"{x['id']} expected {x['home']} vs {x['away']} ({x['status']})"
            )
    if s["calendar"] and not any("calendar" in m for m in missing) and not conflicts:

        def slot_accepts(g, slot):
            return all(
                not g.get(k) or g[k] == slot[k] for k in ("round", "time", "date")
            ) and (not slot.get("lock") or accepts(locks[slot["lock"]], g))

        for g in distinct_matches(games, s["calendar"], slot_accepts):
            fail("SLOT", f"R{g['round']} {g['home']} has no matching active broadcast")
    return {
        "status": "invalid"
        if errors
        else "infeasible"
        if conflicts
        else "incomplete"
        if missing
        else "feasible",
        "errors": errors,
        "missing": missing,
        "conflicts": conflicts,
    }
