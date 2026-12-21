# Rusty's AFL Fixture Lab

An interactive GitHub Pages companion to the AFL fixture scheduling specification in [`docs/`](docs/).

## Run locally

Serve this directory over HTTP so the site can fetch and render the Markdown source documents:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Decision room

Open [the mobile decision room](https://mattboys.github.io/rustys-afl-fixture/decisions/) or read [Matt's setup guide](decisions/SETUP.md). Questions are public. Discussions use Supabase with two authorised accounts. Never commit private exports or credentials.

For local checks, serve the site on port 8000. Run `python3 .github/decision-tests/mobile.py` with Playwright and Chromium installed. The test mocks email and database requests. To exercise the SQL permissions in an isolated PostgreSQL instance, install `@electric-sql/pglite` outside the checkout, copy `.github/decision-tests/access.mjs` alongside that installation and run the copy with Node from the repository root.

## Publish with GitHub Pages

The workflow in `.github/workflows/pages.yml` deploys the repository root to GitHub Pages on pushes to `main` and on manual dispatch. In the repository settings, set **Pages → Build and deployment → Source** to **GitHub Actions**.

The supplied specification has unresolved fixture data. The site presents the complete documented material and audits candidate JSON schedules, but does not claim to generate a valid season until missing round assignments, conditional opponents, and game dates are provided.