# Cloudflare today, and can FlareSolverr / Byparr get past it? (2026-12-12)

## Setup

- Script: `cloudflare_solver_test.py`, full matrix in `cloudflare_solver_status.json`.
- Cloudflare detection: `curl_cffi` with `firefox133` and `chrome131`; a URL is
  *behind Cloudflare* if a response carries `server: cloudflare` or `cf-ray`, and
  *challenged* if every profile gets `cf-mitigated: challenge` (or a 403/429/503
  challenge page).
- Solvers, both run locally in Docker from a KTH IP, called through the same
  FlareSolverr `POST /v1 {"cmd": "request.get"}` API, 60 s budget:
  - FlareSolverr `ghcr.io/flaresolverr/flaresolverr:latest` (v3.5.2, Chrome 152)
  - Byparr `ghcr.io/thephaseless/byparr:latest` (image of 2026-11-05)
- 4 runs for the 15 Cloudflare/403 rows: 2 full-matrix runs and 2 repeat runs
  (`for m in biorxiv ssrn …; do ./cloudflare_solver_test.py --match "$m" --out …; done`).
  A solver *passes* a run when it returns HTTP 200 with the target page's own
  title, not a challenge page.
- The first run's challenge flag also matched Cloudflare's `challenge-platform`
  script, which Cloudflare injects into pages it lets through, too. Its rows
  were re-judged by page title, and the regex no longer uses that marker.

## What is behind Cloudflare today

15 of the first 40 URLs are served by Cloudflare. 9 of them challenge `curl_cffi` on every profile
(the full-text URLs added later are summarized in the README):

- bioRxiv full-text HTML (the PDF is behind Cloudflare too, but not challenged)
- SSRN
- TechRxiv, ChemRxiv: new since 2026-11-28, when `curl_cffi` `chrome124` got 200 on both
- PhilArchive
- CORE reader
- ACM DL abstract and PDF
- ResearchGate

They are behind Cloudflare but not challenged for at least one profile:
medRxiv, PsyArXiv, Europe PMC and PeerJ (`chrome131` challenged, `firefox133`
passes), and F1000Research. Zenodo is not Cloudflare: its nginx serves a
"Verifying…" page to `firefox133` and a 403 to `chrome131`.

## Solver results on the 9 challenged URLs (passes out of 4 runs)

| URL | FlareSolverr | Byparr | page behind the challenge |
|---|---|---|---|
| bioRxiv HTML | 0/4 (timeout) | **4/4** | full text (59k chars) |
| SSRN | 0/4 (1/4 on the dead fixture) | **4/4** | abstract page (new fixture 4573321) |
| TechRxiv | 1/4 | **3/4** | abstract page |
| ChemRxiv | 1/4 | 0/4 (timeout) | abstract page |
| PhilArchive | 0/4 | **4/4** | abstract page (new fixture DUSWLH) |
| CORE reader | 0/4 | **4/4** | full-text reader (new fixture 656680140); PDF text in 1/4 runs only |
| ACM DL abstract | **4/4** | 1/4 | abstract page |
| ACM DL PDF | 0/4 (159-byte `<embed>`) | 4/4, partial | pdf.js viewer HTML: only the rendered pages' text (8–15k chars of a 16-page paper) |
| ResearchGate | 0/4 | 0/4 | still the `researchgate.net` block page (2.8 kB), even with a `cf_clearance` cookie |

Other observations:

- **medRxiv blocks both headless browsers** ("Cloudflare has blocked this
  request. Probably your IP…", 0/4 each) while `curl_cffi` gets the full page.
  It is not a challenge but a block of the automated browser itself.
- **Europe PMC**: FlareSolverr 4/4, Byparr 0/4 (408 timeout).
- **PDFs**: neither solver returns PDF bytes. FlareSolverr returns Chrome's
  viewer `<embed>`. Byparr tries to fetch the bytes, but its patched
  Playwright refuses `APIRequestContext.fetch`, so it falls back to the
  viewer's HTML. For an uncloaked PDF (bioRxiv) the right tool is plain
  `curl_cffi`. For ACM DL, the solver's `cf_clearance` cookie and user agent
  would have to be replayed (untested here).
- Results change from run to run: the same URL flips between pass and
  timeout within minutes (TechRxiv, ChemRxiv, SSRN on FlareSolverr; ACM DL
  abstract on Byparr).

## Findings

- **Together, the two solvers get past 8 of the 9 challenged URLs at least once.**
  ResearchGate is the only URL neither ever passed.
- The first measurement of SSRN, PhilArchive and CORE hit dead fixtures:
  the challenge was passed, but the page behind it was "removed", "not
  found", or a 404. These fixtures, and the dead PsyArXiv and EarthArXiv ones,
  were replaced by live papers and the 5 rows re-measured (4 runs each); the
  table shows the new fixtures. PsyArXiv is behind Cloudflare but not
  challenged; EarthArXiv is not behind Cloudflare.
- **Byparr is the stronger solver today** (bioRxiv, TechRxiv, SSRN-class
  pages pass reliably). FlareSolverr mostly times out on Turnstile challenges
  but is the better one on ACM DL and Europe PMC. Neither is reliable alone.
- **A headless browser is not a superset of `curl_cffi`**: medRxiv and the
  bioRxiv PDF are reachable with `curl_cffi` and not, or not usefully, with
  either solver.
- A practical chain is `curl_cffi` (firefox profile), then Byparr, then
  FlareSolverr, with PDFs fetched by replaying the solver's cookies.
