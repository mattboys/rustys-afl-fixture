"""Generate linear bounds over either observed (1) or optional (BoolVar) games."""

from collections import defaultdict
from itertools import combinations

from .spec import DS, MCG, WA, day, required, vic


def constraints(s, games, bye, check):
    # check(rule, context, expression, lower, upper)
    teams = s["teams"]
    rounds = range(1, s["rounds"] + 1)
    (
        homes,
        away,
        travel,
        trips,
        west,
        hosts,
        meet,
        dates,
        uses,
        counts,
        local,
        sharing,
    ) = [defaultdict(list) for _ in range(12)]
    for g, z in games:
        r, h, a, v = g["round"], g["home"], g["away"], g["venue"]
        d = day(g.get("date"))
        homes[h, r].append(z)
        away[a, r].append(z)
        hosts[h, a].append(z)
        meet[frozenset((h, a)), r].append(z)
        counts[h, v].append(z)
        if vic(s, h):
            local[a, r].append(z)
        if h in WA:
            west[a, r, h].append(z)
        outside = s["venues"].get(v, {}).get("state") not in (None, "VIC")
        if outside:
            for t in (h, a):
                travel[t, r].append(z)
        policy = s["policy"]["a4"]
        # Until resolved, report only trips common to both interpretations.
        qualifies = {"location": outside, "opponent": not vic(s, h)}.get(
            policy, outside and not vic(s, h)
        )
        if qualifies:
            trips[a, r].append(z)
        if r == s["gather_round"]:
            trips[h, r].append(z)
        if d:
            dates[h, d].append(z)
            dates[a, d].append(z)
            if v:
                uses[v, d].append(z)
            if not v:
                continue
            primary = teams[h]["primary"]
            if primary == DS and not (
                v == MCG and (teams[a]["primary"] == MCG or not vic(s, a))
            ):
                sharing[d, DS].append(z)
            if primary == MCG:
                sharing[d, MCG].append(z)
                if v == DS and vic(s, a) and teams[a]["primary"] != DS:
                    sharing[d, "restricted"].append(z)
    for key, z in uses.items():
        check("A14", str(key), sum(z), None, 1)
    for d in sorted({d for d, k in sharing}):
        check("SHARING", f"{d} Docklands hosts", sum(sharing[d, DS]), None, 1)
        n = len(teams)
        check(
            "SHARING",
            f"{d} MCG hosts",
            sum(sharing[d, MCG]) + n * sum(sharing[d, "restricted"]),
            None,
            n + 1,
        )
    for t, d in dates:
        window = sum(
            sum(z)
            for (team, j), z in dates.items()
            if t == team and 0 <= (j - d).days <= s["days_off"]
        )
        check("A13", f"{t} from {d}", window, None, 1)
    # Every pair plays once or twice. The excess above one per rival is the double-up count.
    for t in teams:
        total = sum(sum(hosts[t, u]) + sum(hosts[u, t]) for u in teams if u != t)
        check(
            "A10", t + " double-ups", total - len(teams) + 1, s["doubles"], s["doubles"]
        )
    for h, a in combinations(teams, 2):
        pair = frozenset((h, a))
        mandatory = a in required(teams[h]) or h in required(teams[a])
        check(
            "A10",
            f"{h} vs {a}",
            sum(hosts[h, a]) + sum(hosts[a, h]),
            2 if mandatory else 1,
            2,
        )
        for x, y in ((h, a), (a, h)):
            check("A12", f"{x} hosting {y}", sum(hosts[x, y]), None, 1)
        for r in rounds:
            check(
                "A11",
                f"{h} vs {a} from R{r}",
                sum(sum(meet[pair, j]) for j in range(r, r + s["rematch_gap"])),
                None,
                1,
            )
    H = {k: sum(homes[k]) for k in bye}
    A = {k: sum(away[k]) for k in bye}
    roles = {"H": H, "A": A, "BYE": bye}
    for t in teams:
        for side, values in roles.items():
            n = s["byes_per_team"] if side == "BYE" else s["homes"]
            check("A1", f"{t} {side}", sum(values[t, r] for r in rounds), n, n)
        boundary = s["bye_boundary"]
        check("A8", t, sum(bye[t, r] for r in rounds if r <= boundary), 1, None)
        check("A9", t, sum(bye[t, r] for r in rounds if r >= boundary), 1, None)
        for r in rounds:
            label = f"{t} R{r}"
            check("GRID", label, H[t, r] + A[t, r] + bye[t, r], 1, 1)
            if t in s["patterns"]:
                side = s["patterns"][t][r - 1]
                check("PATTERN", label + " " + side, roles[side][t, r], 1, 1)
            if r >= 2:
                for x, y in (("Fremantle", "West Coast"), ("West Coast", "Fremantle")):
                    check(
                        "A6",
                        label,
                        sum(west[t, r - 1, x]) + sum(west[t, r, y]),
                        None,
                        1,
                    )
            if r >= 3:
                w = range(r - 2, r + 1)
                check("A7", label, sum(bye[t, j] for j in w), None, 1)
                if vic(s, t):
                    check("A4", label, sum(sum(trips[t, j]) for j in w), None, 2)
                    check("A5", label, sum(sum(travel[t, j]) for j in w), None, 2)
                else:
                    check("A3", label, sum(A[t, j] for j in w), None, 2)
            # Four like games with only byes between, in any possible span.
            for length in range(4, min(r, 4 + s["byes_per_team"]) + 1):
                w = range(r - length + 1, r + 1)
                for side, values in (("A2", A), ("HOME", H)):
                    check(
                        side,
                        label,
                        4 * sum(values[t, j] for j in w)
                        + 3 * sum(bye[t, j] for j in w),
                        None,
                        3 * length + 3,
                    )
        if t in s["trips"]:
            for r, j in ((10, 9), (14, 15)):

                def eligible(i, t=t):
                    return sum(local[t, i]) if s["trips"][t] == "VIC" else A[t, i]

                if t == "Gold Coast" and r == 10:
                    check("TRIP", t + " R10", A[t, r], 1, 1)
                else:
                    check("TRIP", f"{t} R{r}", eligible(r) + bye[t, r], 1, 1)
                    check("TRIP", f"{t} R{j}", eligible(j) - bye[t, r], 0, None)
    for q in s["quotas"]:
        t, v, n = q["home"], q["venue"], q["count"]
        check("QUOTA", f"{t} at {v}", sum(counts[t, v]), n, n)
        for r in q["rounds"]:
            check("SECONDARY", f"{t} R{r} at {v}", H[t, r], 1, 1)
    for x in s["restrictions"]:
        for r in x["rounds"]:
            check("RESTRICTED", f"{x['home']} R{r}", H[x["home"], r], 1, 1)
    for r, names in s["byes"].items():
        for t in names:
            check("BYE", f"{t} R{r}", bye[t, int(r)], 1, 1)
    for x in s["bye_choices"]:
        check(
            "BYE",
            str(x),
            sum(bye[t, x["round"]] for t in x["teams"]),
            x["count"],
            x["count"],
        )
    for x in s["locks"]:
        if x["status"] == "NOT LOCKED":
            check(
                "LOCK",
                x["id"],
                sum(
                    z
                    for g, z in games
                    if (g["round"], g["home"], g["away"])
                    == (x["round"], x["home"], x["away"])
                ),
                1,
                1,
            )
    return H, A
