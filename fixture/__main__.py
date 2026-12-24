import argparse
import json
from pathlib import Path

from .validate import validate


def main():
    parser = argparse.ArgumentParser(description="Validate or generate AFL schedules")
    parser.add_argument("--spec", type=Path, default=Path("season.json"))
    sub = parser.add_subparsers(required=True, dest="command")
    sub.add_parser("validate").add_argument("candidate", type=Path)
    sub.add_parser("solve").add_argument(
        "--seconds", type=float, default=60, help="per optimisation phase"
    )
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text())
        if args.command == "solve":
            from .solve import solve

            if args.seconds <= 0:
                parser.error("--seconds must be positive")
            result = solve(spec, args.seconds)
        else:
            candidate = json.loads(args.candidate.read_text())
            report = validate(spec, candidate)
            result = {"status": report["status"], "validation": report}
            if isinstance(candidate, dict):
                for key in ("matches", "byes"):
                    result[key] = candidate.get(key, [])
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError) as e:
        result = {"status": "invalid", "reason": str(e)}
    print(json.dumps(result, indent=2))
    return {
        "feasible": 0,
        "invalid": 1,
        "incomplete": 2,
        "infeasible": 3,
        "unknown": 4,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
