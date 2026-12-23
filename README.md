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