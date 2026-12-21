"""Rebuild the source snapshot from the seven Markdown documents."""

import json
from pathlib import Path


def doc(n):
    return next(Path("docs").glob(f"0{n}-*.md")).read_text()


def rows(section):
    return [
        [cell.strip().replace("**", "") for cell in line.split("|")[1:-1]]
        for line in section.splitlines()
        if line.startswith("|")
    ][2:]


def names(cell):
    return [] if cell == "—" else cell.split(", ")


def extract():
    params = dict(rows(doc(1).split("## Key Parameters")[1]))
    rules = dict(
        row
        for row in rows(doc(2))
        if row[0][0:1] in ("A", "P") and row[0][1:].isdigit()
    )
    vic, rest = doc(3).split("### Interstate Teams")
    other, rest = rest.split("## Interstate Pairs")
    pairs, ladder = rest.split("## Ladder")
    teams = {}
    venues, gather = doc(5).split("### Gather")
    grounds = {}
    aliases = {}
    for code, name, city, hosts in rows(venues):
        grounds[name] = {"state": city.split(", ")[1], "location": city, "code": code}
        aliases.update(dict.fromkeys(code.split(" / "), name))
    gather_rows = rows(gather.split("## MCG")[0])
    for v, city in gather_rows:
        grounds.setdefault(v, {"state": "SA", "location": city})
    gather = [v for v, city in gather_rows]
    for name, state, primary, secondary in [
        (n, "VIC", p, s) for n, p, s, _ in rows(vic)
    ] + rows(other):
        teams[name] = {
            "state": state,
            "primary": aliases.get(primary, primary),
            "secondary": [aliases.get(s, s.split(" (")[0]) for s in names(secondary)],
        }
    for label, pos, team in rows(ladder):
        if label:
            bracket = label[0]
        teams[team].update(bracket=bracket, position=int(pos[1:]))
    for team, regular, assigned, conditional in rows(doc(4)):
        teams[team].update(
            regular=names(regular),
            assigned=names(assigned),
            conditional=None if conditional == "TBD" else [],
        )
    base, limits = doc(6).split("## Restricted Opponent Slots")
    limits, patterns = limits.split("## Pre-Filled Home/Away Sequences")
    patterns, counts = patterns.split("## Partially-Filled Team Schedules")
    counts, standard = counts.split("## Standard Time Slots Per Round")
    locks = []
    for section in base.split("### Round ")[1:]:
        r = int(section.split()[0])
        for i, (time, venue, h, a, status) in enumerate(rows(section)):
            row = {
                "id": f"{r}.{i + 1}",
                "round": r,
                "time": time,
                "date": None,
                "venue": None if venue in ("TBD", "—") else aliases.get(venue, venue),
                "status": status if status != "—" else "UNLABELLED",
            }
            for side, raw in (("home", h), ("away", a)):
                row[side] = raw if raw in teams else None
                if raw not in teams:
                    row[side + "_source"] = raw
                    if "Victorian" in raw or "Interstate" in raw:
                        row[side + "_vic"] = "Victorian" in raw
            locks.append(row)
    restrictions = [
        {
            "home": h,
            "rounds": list(map(int, names(rs))),
            "venue": aliases.get(v, v),
            "opponents": names(o),
        }
        for h, rs, v, o in rows(limits)
    ]
    quotas = [
        {"home": h, "venue": v, "rounds": list(map(int, rs)), "count": n}
        for h, v, rs, n in [
            ("Gold Coast", "Marrara Oval", [11, 12, 13, 22], 4),
            ("Gold Coast", "Riverway Stadium", [17, 18], 2),
            ("Hawthorn", "Cazaly's Stadium", [11, 12, 13, 22], 4),
            ("Melbourne", "Traegar Park", [11, 12, 13, 22], 4),
            ("Greater Western Sydney", "Manuka Oval", [8, 13, 22], 4),
            ("Western Bulldogs", "Eureka Stadium", [13, 22], 2),
            ("Collingwood", "Docklands Stadium", [], 2),
        ]
    ]
    return {
        "parameters": params,
        "rules": rules,
        "rounds": 27,
        "homes": 12,
        "byes_per_team": 3,
        "doubles": 6,
        "bye_boundary": 16,
        "rematch_gap": 5,
        "days_off": 5,
        "teams": teams,
        "pairs": [p.split(" & ") for p, _ in rows(pairs)],
        "venues": grounds,
        "gather": gather,
        "gather_round": 6,
        "quotas": quotas,
        "restrictions": restrictions,
        "locks": locks,
        "patterns": {
            s.split(" (")[0]: rows(s)[0][1:] for s in patterns.split("### ")[1:]
        },
        "byes": {
            "4": ["West Coast"],
            "6": ["North Melbourne"],
            "7": ["Fremantle"],
            "9": names(
                "Collingwood, Essendon, Greater Western Sydney, North Melbourne, St. Kilda"
            ),
            "11": ["Brisbane"],
            "23": ["Fremantle", "West Coast"],
            "26": ["Fremantle", "West Coast"],
        },
        "bye_choices": [{"round": 6, "teams": ["Brisbane", "Sydney"], "count": 1}],
        "reported_counts": {t: list(map(int, c)) for t, *c in rows(counts)},
        "standard_slots": dict(rows(standard)),
        "calendar": None,
        "policy": {
            "times": None,
            "a4": None,
            "mcg": None,
            "conditional": None,
            "sharing": None,
            "preferences": None,
        },
        "trips": {"Gold Coast": "any", "Hawthorn": "VIC", "Melbourne": "VIC"},
    }


if __name__ == "__main__":
    print(json.dumps(extract(), indent=2, ensure_ascii=False))
