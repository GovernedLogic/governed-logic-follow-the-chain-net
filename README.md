# Follow the Chain

This repository holds the static site for https://followthechain.net/.

It is a machine-first, human-later rendering of the governed logic argument. The author is Paul André Couchoud.

## Status

The public argument text is still a placeholder. Archive will supply the text of `llms.txt`. The page will use that text after Paul approves it. Every entry in `defects.json` is marked `DRAFT_PENDING_PAUL`.

This tree is a local build. It has not been published from this work.

## What is here

GitHub Pages is intended to serve the root of the `main` branch.

- `robots.txt` allows all crawlers and points to the sitemap
- `sitemap.xml`
- `llms.txt` (placeholder structure)
- `schema.jsonld` and `context.jsonld`
- `defects.json` and `defects.schema.json`
- `index.html` and `styles.css`
- `404.html`
- `CNAME` (exactly `followthechain.net`)
- `.nojekyll`

There is no Actions deploy workflow. Pages should be enabled from the `main` branch root after Paul approves publication.

## Validation

Use Python 3.12:

    python3.12 -m venv .venv
    .venv/bin/pip install -r requirements-validate.txt
    .venv/bin/python scripts/validate.py

The same script runs in GitHub Actions on push and on pull request.
