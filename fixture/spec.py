"""Shared domain predicates and input readiness checks."""

import itertools
import re
from collections import Counter, defaultdict
from datetime import date

MCG = "Melbourne Cricket Ground"
DS = "Docklands Stadium"
BIG = {"Carlton", "Essendon"}
MCG_CLUBS = {"Collingwood", "Hawthorn", "Melbourne", "Richmond"}
WA = {"West Coast", "Fremantle"}
OPTIONS = {
    "a4": {"opponent", "location"},
    "mcg": {"both", "host"},
    "conditional": {"free", "listed"},
    "sharing": {"strict"},
    "preferences": {"adjacent-counts"},
    "times": {"fixed"},
}


def day(value):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return None


def vic(s, t):
    return s["teams"][t]["state"] == "VIC"


def required(team):
    return set(team["regular"] + team["assigned"] + (team["conditional"] or []))


def grounds(s, r, h, a):
    team = s["teams"][h]
    allowed = {team["primary"], *team["secondary"]}
    if h == "Collingwood" and a not in BIG | MCG_CLUBS:
        allowed.add(DS)
    if r == s["gather_round"]:
        allowed = set(s["gather"]) if vic(s, h) else allowed.intersection(s["gather"])
    if (h in BIG and a in BIG | MCG_CLUBS) or (
        s["policy"]["mcg"] == "both" and a in BIG and h in MCG_CLUBS
    ):
        allowed.intersection_update({MCG})
    for q in s["quotas"]:
        if q["home"] == h:
            if r in q["rounds"]:
                allowed.intersection_update({q["venue"]})
            elif len(q["rounds"]) == q["count"]:
                allowed.discard(q["venue"])
    for x in s["restrictions"]:
        if h == x["home"] and r in x["rounds"]:
            if a not in x["opponents"]:
                return set()
            allowed.intersection_update({x["venue"]})
    return allowed


def fits(s, x, h, a, v):
    for side, t in (("home", h), ("away", a)):
        if x.get(side) and x[side] != t:
            return False
        if side + "_vic" in x and x[side + "_vic"] != vic(s, t):
            return False
    return x["status"] == "NOT LOCKED" or not x["venue"] or v is None or x["venue"] == v


def inspect(s):
    """Keep missing information and provable contradictions separate."""
    missing = []
    conflicts = []
    teams = s["teams"]
    for key, choices in OPTIONS.items():
        if s["policy"].get(key) not in choices:
            missing.append("policy." + key)
    for t, data in teams.items():
        n = len(required(data))
        if n > s["doubles"]:
            conflicts.append(f"A10 {t} has {n} mandatory opponents")
        if n < s["doubles"] and s["policy"]["conditional"] != "free":
            missing.append(f"A10 {t} needs {s['doubles'] - n} double-up(s)")
    locks = defaultdict(list)
    pairs = defaultdict(list)
    for x in s["locks"]:
        r, h, a = x["round"], x["home"], x["away"]
        locks[r].append(x)
        if h and a:
            pairs[tuple(sorted((h, a)))].append((r, h))
            if not any(fits(s, x, h, a, v) for v in grounds(s, r, h, a)):
                conflicts.append(f"VENUE R{r} {h} vs {a} at {x['venue']}")
    for pair, events in pairs.items():
        events.sort()
        if len(events) > 2:
            conflicts.append(f"A10 {pair} scheduled {len(events)} times")
        if len({h for r, h in events}) < len(events):
            conflicts.append(f"A12 repeated host for {pair}")
        for (r, _), (j, _) in itertools.pairwise(events):
            if j - r < s["rematch_gap"]:
                conflicts.append(f"A11 {pair} R{r} and R{j}")
    for r, rows in locks.items():
        b = len(s["byes"].get(str(r), [])) + sum(
            x["count"] for x in s["bye_choices"] if x["round"] == r
        )
        if 2 * len(rows) + b > len(teams):
            conflicts.append(f"GRID R{r} requires {len(rows)} games and {b} byes")
        vic_needed = sum(
            (vic(s, x[k]) if x[k] else x.get(k + "_vic", False))
            for x in rows
            for k in ("home", "away")
        ) + sum(vic(s, t) for t in s["byes"].get(str(r), []))
        if vic_needed > sum(vic(s, t) for t in teams):
            conflicts.append(f"GRID R{r} requires {vic_needed} Victorian clubs")
    calendar = s["calendar"]
    if not calendar:
        missing.append("calendar")
    else:
        if len(calendar) != len(teams) * s["homes"]:
            missing.append("calendar must supply exactly one active slot per match")
        ids = Counter()
        fixed = {x["id"]: x for x in s["locks"] if x["status"] != "NOT LOCKED"}
        dates = defaultdict(list)
        for i, slot in enumerate(calendar):
            d = day(slot.get("date"))
            time = slot.get("time") or ""
            r = slot.get("round")
            if (
                not d
                or type(r) != int
                or not 1 <= r <= s["rounds"]
                or not re.fullmatch(
                    d.strftime("%a") + r" (?:1[0-2]|[1-9]):[0-5]\d(?:am|pm)", time
                )
            ):
                missing.append(f"invalid calendar slot {i}")
                continue
            dates[r].append(d)
            key = slot.get("lock")
            if key:
                ids[key] += 1
                if (
                    key not in fixed
                    or fixed[key].get("date") not in (None, slot["date"])
                    or (r, time)
                    != (
                        fixed[key]["round"],
                        fixed[key]["time"],
                    )
                ):
                    conflicts.append(f"SLOT {i} contradicts lock {key}")
        if ids != Counter(fixed.keys()):
            missing.append("calendar must reference each fixed lock exactly once")
        for r, j in zip(sorted(dates), sorted(dates)[1:]):
            if max(dates[r]) >= min(dates[j]):
                conflicts.append(f"SLOT rounds {r} and {j} out of order")
    return missing, conflicts
