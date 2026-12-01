# Follow the Chain local build notes

Local tree: `/workspace/ftc-build-1130/`. This is a git repository on `main` with no remote added. Nothing was pushed. GitHub Pages was not enabled. No DNS record was changed. No existing repository was edited. The file `CNAME` in this new local tree contains exactly `followthechain.net` and a newline, as directed. `governedlogic.com` and `GovernedLogic/GovernedLogic` were not touched.

## What exists

Site files at the repository root, intended for GitHub Pages from the `main` branch root:

- `robots.txt` allows every user agent, has `Allow: /`, and has no `Disallow` lines
- `sitemap.xml`
- `llms.txt` (placeholder structure)
- `schema.jsonld` and `context.jsonld`
- `defects.json` and `defects.schema.json`
- `index.html` and `styles.css`
- `404.html`
- `CNAME`
- `.nojekyll`
- `README.md`
- `scripts/validate.py`
- `.github/workflows/validate.yml` (read-only checks on push and pull request)
- `requirements-validate.txt`

There is no `.github/workflows/pages.yml`.

Screenshots and the contact sheet are not in git. They live at `/workspace/ftc-build-1130/local-preview/`.

## robots.txt sitemap form

`robots.txt` uses the absolute line:

`Sitemap: https://followthechain.net/sitemap.xml`

The robots protocol expects an absolute URI for that field, so a relative `Sitemap: /sitemap.xml` was not used in `robots.txt`. The relative path `/sitemap.xml` is linked from the HTML head and works on the local server. It will also work once the site is served at the custom domain.

## Placeholders waiting on Archive and Paul

- The first line of `llms.txt` names Jesus Christ the Logos. The full argument text is not present. A note immediately after that line states that Archive will supply the text, and that it will be published only after Paul approves it. Words below that note are limited to already approved facts and structural labels.
- The document title and the thesis sentence on `index.html` also name Jesus Christ the Logos. The thesis is marked as a placeholder in an HTML comment, not as visible draft chrome. Visible words match `llms.txt`. The current thesis is: "Jesus Christ the Logos is the referent of the chain."
- Time and Identity are resolved first principles. The chain ends at the ground.
- Every defect vector is `DRAFT_PENDING_PAUL`.

## schema.jsonld

The file `schema.jsonld` is a JSON-LD array of node objects. Each element carries its own `@context` reference to `https://followthechain.net/context.jsonld`. The array holds the eight domain entities, one descriptor node, and each triple as its own element. The same array is embedded in `index.html`.

Each triple has `subject`, `predicate` (exactly one of `grounds`, `entails`, `is-identical-to`), `object`, and `grounding_link`. Domain-subject strings and other machine-readable claims of eight or more characters are words already visible on the page, except the required predicate name `is-identical-to`, which the gate also requires as that exact token.

The eight domain entities are named `being`, `identity`, `time`, `logic`, `intelligibility`, `meaning`, `obligation`, and `correspondence`, in the entity-list order from the spec. That order is not the canon chain order.

The descriptor node holds `chain_order`. That field is the canon order: Being, Identity, Meaning, Logic, Correspondence, Intelligibility, Time, Obligation. The author name on that node is Paul André Couchoud.

The identity chain is exactly three `is-identical-to` triples, each with `adjudication_status` set to `closed`:

- Logos = Ground
- Jesus = Logos
- Jesus = Ground

## defects.json

Source, read only, from Google Drive file `1Fqj9ojEVhmnEWJDewwT3jQMl-dCaBsjm`, named `On_the_Nature_of_Ultimate_Grounding_v0.7_Grok_no_genealogy_2026-10-31.txt`, modified `2026-10-31T07:43:52.223Z` (3:43 AM America/New_York on 31 October 2026). The brief described a 30 October file of 667 lines. This is the only Grok-titled copy of the treatise in Drive. It has 760 lines (379 of them nonempty). The document header calls it working draft 0.7, 26 September 2026.

There are 12 draft vectors. All are `DRAFT_PENDING_PAUL`. The six required identifiers are present, and six further entries are taken from the seed's stated failure conditions.

## Validation

The script `scripts/validate.py` was run in a fresh Python 3.12 virtual environment, the same version family requested for GitHub Actions `ubuntu-latest` with `python-version: "3.12"`. Dependencies were installed from `requirements-validate.txt`. Result: 31 passed, 0 failed.

A copy of the output is at `/workspace/ftc-build-1130/local-preview/validate-output.txt`.

PyLD expanded the `schema.jsonld` array with a document loader that only reads local files. html5lib checked the HTML. jsonschema checked `defects.json`. An accessibility sanity pass confirmed `lang`, title, a single `h1`, a `main` landmark, heading order, link text, a focus style, and contrast of at least 4.5:1.

## Local render

A local server was used on a port in the 5100-5199 range and later stopped by that exact process id. Playwright used system Chrome.

- `/workspace/ftc-build-1130/local-preview/index-1440w-js-on.png`
- `/workspace/ftc-build-1130/local-preview/index-390w-js-on.png`
- `/workspace/ftc-build-1130/local-preview/index-320w-js-on.png`
- matching `*-js-off.png` files at the same widths
- `/workspace/ftc-build-1130/local-preview/contact-sheet.png`

## Go-live steps still pending

These steps are listed only. They were not performed.

1. Paul approves this local result, including later replacement of the placeholder text.
2. Archive delivers the `llms.txt` argument text. After Paul approves it, replace the placeholder and keep `index.html` on the same words.
3. Paul reviews `defects.json`. Every vector is still `DRAFT_PENDING_PAUL`.
4. Push this repository to `GovernedLogic/governed-logic-follow-the-chain-net`. No remote is configured here.
5. In the GitHub repository settings, set Pages to serve from the `main` branch root, not from `/docs` and not from GitHub Actions.
6. Set the custom domain to `followthechain.net`. The `CNAME` file is already in the root.
7. After the certificate is issued, turn on Enforce HTTPS.
8. At Squarespace DNS, for `followthechain.net` only, set the records below. Do not change `governedlogic.com` DNS.
9. If GitHub displays a domain-verification TXT record when the custom domain is saved, add that exact value at Squarespace. Do not invent a TXT value in advance.
10. Confirm that `https://followthechain.net/` serves this site, that `www.followthechain.net` reaches it, and that HTTPS is enforced.
11. Vera gates the live result. Nothing is published without Paul's own go.

### DNS records Paul must set at Squarespace

These are the documented GitHub Pages addresses. They were not applied in this work.

For the apex `followthechain.net`:

- `A` `185.199.108.153`
- `A` `185.199.109.153`
- `A` `185.199.110.153`
- `A` `185.199.111.153`
- `AAAA` `2606:50c0:8000::153`
- `AAAA` `2606:50c0:8001::153`
- `AAAA` `2606:50c0:8002::153`
- `AAAA` `2606:50c0:8003::153`

For `www.followthechain.net`:

- `CNAME` `governedlogic.github.io`
