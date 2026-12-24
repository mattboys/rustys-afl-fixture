# Rusty's AFL Fixture Lab

An interactive GitHub Pages companion to the AFL fixture scheduling specification in [`docs/`](docs/).

## Run locally

Serve this directory over HTTP so the site can fetch and render the Markdown source documents:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Decision room

Open [the mobile Decision Room](https://mattboys.github.io/rustys-afl-fixture/decisions/). Choose a question and use **Copy page link** to send it to a friend. Anyone with the link can read the public question. No account or database setup is required.

Write feedback and optionally add your name. Use **Share feedback** on supported devices or **Copy feedback** and paste it into a message. **Drafts** lets you review, select, share and clear several notes. Each message includes the question and a link. Nothing is sent automatically. Drafts stay in this browser profile until cleared, and anyone using it can read them. If storage is blocked, copy the note before leaving the page.

Paste feedback into Codex for review. Record only approved public decisions in `decisions/history.json` in chronological order. Each entry has a stable `topic` ID from the question URL, an ISO `date`, a `status` and a short `summary`. Entries appear on the relevant question after deployment. Keep personal comments out of Git.

To test locally, serve the site on port 8000 and run `python3 .github/decision-tests/mobile.py` with Playwright and Chromium installed. The test simulates the phone share sheet.

## Publish with GitHub Pages

The workflow in `.github/workflows/pages.yml` deploys the repository root to GitHub Pages on pushes to `main` and on manual dispatch. In the repository settings, set **Pages → Build and deployment → Source** to **GitHub Actions**.

The supplied specification has unresolved fixture data. The site presents the complete documented material and audits candidate JSON schedules, but does not claim to generate a valid season until missing round assignments, conditional opponents, and game dates are provided.
## Validate and generate fixtures

Read [the specification review](REVIEW.md) first. The checked-in season is **infeasible** and also lacks calendar and policy data. The solver stops before search and reports both. No generated AFL season is included.

From the repository root with Python 3.12:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m fixture solve > blockers.json  # expected exit 3 for season.json
python -m fixture validate candidate.json > report.json
python -m fixture --spec resolved.json solve --seconds 60 > result.json
```

Validation alone uses the standard library. The last two commands require your candidate or a separately resolved copy of the season. Use a different output path from the input. GitHub Pages publishes the repository root, so keep private schedules out of version control.

Open **Algorithm lab → Audit a schedule → Open fixture or Python report** on the local site. Select any of the command outputs. Expand rounds for fixtures and byes or inspect reported conflicts and missing inputs. The imported report describes the file as supplied. Editing clears it. Run the Python validator again to verify edits. The in-browser audit is a separate partial check.

### Data contract

* `python -m fixture.extract > season.json` rebuilds the source snapshot. The extractor relies on the current Markdown layout and transcribes prose requirements explicitly. Review changes to those sections manually. Make decisions in a separate JSON copy. The reported filled counts are informational.
* Candidates contain `matches` (integer `round`, exact `home`, `away`, canonical `venue` from the JSON keys, ISO `date`, and `time` such as `Thu 7:10pm`) and `byes` (integer `round`, `team`). Solve adds scores, proven objectives and validation. Validate returns the input arrays and a fresh report. Partial grids can expose definite violations but cannot establish feasibility.
* To solve, correct the conflicts in the source copy. Set `calendar` to one object per active broadcast, e.g. `{"round":1,"date":"YYYY-MM-DD","time":"Wed 7:10pm","lock":"1.1"}` with an actual Wednesday. Reference every fixed row ID exactly once. Omit `lock` on open slots. Duplicate times represent separate slots. NOT LOCKED pairs must play in the given round and direction but use any legal slot. The authoritative active calendar must settle the standard vs special slot question. The template alone cannot determine which slots to use.
* Replace null policy values **only after confirmation**. Supported choices are `a4` = `opponent` or `location`, `mcg` = `both` or `host`, `conditional` = `listed` (supply all remaining opponents as arrays) or `free` (solver fills remaining places), `sharing` = `strict` (apply the same-day conditions even in Gather Round), `times` = `fixed` (retain all times except NOT LOCKED), and `preferences` = `adjacent-counts`. Other interpretations require changes to the rules before solving. Null opponents in open slots are decision variables subject to classifications and restrictions.
* CP-SAT selects one legal home/away/ground combination per broadcast. The validator evaluates the same bounds on concrete games and separately checks distinct broadcast assignments. P1 maximises opposite roles for playing pairs. Once P1 is proven optimal its score is fixed, then P2 maximises interstate alternations in adjacent playing rounds. Each phase gets the specified search seconds. A feasible export may have only partial optimality proof. Check `proven` for both names.
* Exit codes are 0 feasible, 1 invalid candidate or malformed input, 2 incomplete requirements or grid, 3 proven infeasible, 4 search ended without a solution or proof. Known contradictions take precedence over missing data. Full-season runtime and feasibility after corrections remain unverified. Tests use fictional four-club inputs for successful solves.
