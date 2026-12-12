# Can AI Agents Read Scientific Papers?

## TL;DR

Open access is not the same as agent-readable.

- Both **Claude** and **Codex** reliably read `arXiv` HTML/PDF, `PubMed Central`, `PLOS ONE`, `ACL Anthology` PDFs, `NeurIPS` PDFs, and plain `GitHub Pages`.
- **Codex** additionally succeeded on `DIVA Portal`, `F1000Research`, and `OpenReview` PDFs.
- **Claude** succeeded on the direct `Internet Archive` PDF that **Codex** currently fails to fetch.
- The main failure modes are not copyright or paywalls. They are bot protection, JavaScript-heavy delivery, and fetch/runtime incompatibilities.

For authors who want the broadest agent accessibility today, **arXiv HTML/PDF remains the safest target**. `PubMed Central`, `PLOS ONE`, `ACL Anthology` PDF, and `NeurIPS` PDF are also strong.

## Scope

This repo contains **agent-readable paper accessibility measurements** across multiple AI agents using the same URL matrix and the same status taxonomy.

The question is simple:

> Given a URL to a paper or paper landing page, can an AI agent fetch enough content to read the actual paper body and recover the first sentence of the conclusion?

If the answer is no because of 403s, anti-bot middleware, JS-only rendering, or tool failures, that paper is effectively missing from many agent-assisted research workflows.

## Method

We test 41 URLs across 30 major preprint servers, repositories, publisher sites, conference proceedings, and discovery platforms.

Status codes:

- `FULL_TEXT` — paper body retrieved
- `ABSTRACT_ONLY` — landing page loaded, but only abstract/metadata visible
- `OVERFLOW` — content loaded, but exceeded the model/tool context window
- `BLOCKED` — access denied, anti-bot gate, login wall, or equivalent fetch restriction
- `ERROR` — fetch/runtime failure that did not cleanly expose paper content

## Results

### Per-URL Comparison

| Provider | URL type | Claude | Codex |
|----------|----------|:------:|:-----:|
| arXiv | abstract page | ⚠️ `ABSTRACT_ONLY` | ⚠️ `ABSTRACT_ONLY` |
| arXiv | HTML full text | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| arXiv | PDF | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| ar5iv | HTML | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| bioRxiv | HTML full text | ❌ `ERROR` | 🚫 `BLOCKED` |
| bioRxiv | PDF | ❌ `ERROR` | 🚫 `BLOCKED` |
| medRxiv | HTML full text | ❌ `ERROR` | 🚫 `BLOCKED` |
| SSRN | abstract page | ⚠️ `ABSTRACT_ONLY` | 🚫 `BLOCKED` |
| TechRxiv | abstract page | ❌ `ERROR` | 🚫 `BLOCKED` |
| ChemRxiv | abstract page | ❌ `ERROR` | 🚫 `BLOCKED` |
| PsyArXiv | abstract page | ⚠️ `ABSTRACT_ONLY` | ❌ `ERROR` |
| EarthArXiv | abstract page | ⚠️ `ABSTRACT_ONLY` | 🚫 `BLOCKED` |
| OSF Preprints | abstract page | ❌ `ERROR` | 🚫 `BLOCKED` |
| PhilArchive | abstract page | ⚠️ `ABSTRACT_ONLY` | ❌ `ERROR` |
| PREPRINTS.org | abstract page | ⚠️ `ABSTRACT_ONLY` | ⚠️ `ABSTRACT_ONLY` |
| Internet Archive | PDF direct | ✅ `FULL_TEXT` | ❌ `ERROR` |
| Zenodo | record page | 📦 `OVERFLOW` | ⚠️ `ABSTRACT_ONLY` |
| figshare | direct download | ❌ `ERROR` | ❌ `ERROR` |
| HAL | record page | 🚫 `BLOCKED` | 🚫 `BLOCKED` |
| HAL | PDF direct | 🚫 `BLOCKED` | 🚫 `BLOCKED` |
| DIVA Portal | PDF direct | 🚫 `BLOCKED` | ✅ `FULL_TEXT` |
| CORE | reader page | ❌ `ERROR` | 🚫 `BLOCKED` |
| Europe PMC | article page | ❌ `ERROR` | ❌ `ERROR` |
| PubMed Central | article page | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| PLOS ONE | article page | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| eLife | article page | ❌ `ERROR` | ❌ `ERROR` |
| F1000Research | article page | ❌ `ERROR` | ✅ `FULL_TEXT` |
| PeerJ | article page | ❌ `ERROR` | ❌ `ERROR` |
| OpenReview | forum page | ❌ `ERROR` | ⚠️ `ABSTRACT_ONLY` |
| OpenReview | PDF | ❌ `ERROR` | ✅ `FULL_TEXT` |
| IEEE Xplore | abstract page | ❌ `ERROR` | 🚫 `BLOCKED` |
| IEEE Xplore | PDF (stamp) | ❌ `ERROR` | 🚫 `BLOCKED` |
| ACM DL | abstract page | ❌ `ERROR` | 🚫 `BLOCKED` |
| ACM DL | PDF | ❌ `ERROR` | 🚫 `BLOCKED` |
| ACL Anthology | abstract page | ⚠️ `ABSTRACT_ONLY` | ⚠️ `ABSTRACT_ONLY` |
| ACL Anthology | PDF | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| NeurIPS | Paper PDF | ✅ `FULL_TEXT` | ✅ `FULL_TEXT` |
| Semantic Scholar | paper page | ⚠️ `ABSTRACT_ONLY` | 🚫 `BLOCKED` |
| GitHub Pages | github.io page | ⚠️ `ABSTRACT_ONLY` | ✅ `FULL_TEXT` |
| ResearchGate | paper page | ❌ `ERROR` | ⚠️ `ABSTRACT_ONLY` |

### Summary Counts

| Agent | FULL_TEXT | ABSTRACT_ONLY | OVERFLOW | BLOCKED | ERROR | Total |
|------|----------:|--------------:|---------:|--------:|------:|------:|
| Claude | 8 | 10 | 1 | 3 | 19 | 41 |
| Codex | 11 | 6 | 0 | 16 | 7 | 40 |

The SSRN, PsyArXiv, EarthArXiv, PhilArchive and CORE rows were re-run on
2026-12-12 on new papers, because the earlier test URLs had become dead
(removed, not found, 404). All other rows are from the original runs. The 5
new Codex rows ran with `gpt-5.6-terra`: `gpt-5.5`, used for the rest,
is no longer accepted with a ChatGPT login. Each row records its own `model`.
The Codex dataset has no row for the second Zenodo record, hence 40.

Interpretation:

- **Claude** is more likely to collapse hostile or incompatible sites into `ERROR`.
- **Codex** exposes hard access restrictions more clearly as `BLOCKED`.
- Both agents agree on the most robust hosts: `arXiv`, `PMC`, `PLOS ONE`, `ACL PDF`, `NeurIPS PDF`.

See [`webfetch_preprint_status.json`](/home/martin/workspace/prototypes/webfetch-papers/webfetch_preprint_status.json) and [`codex_web_status.json`](/home/martin/workspace/prototypes/webfetch-papers/codex_web_status.json)


### HTTP Response Codes

A naive `curl -L` request reveals how each server responds to a plain HTTP client before any agent-specific logic applies.

```
curl -s -o /dev/null -w "%{http_code}" -L --max-time 20 -A "Mozilla/5.0" "<url>"
```

Stats script: [`curl_http_stats.py`](curl_http_stats.py) — reads `webfetch_preprint_status.json` and cross-tabulates HTTP code against agent-observed status.

| HTTP code | URLs | FULL_TEXT | ABSTRACT_ONLY | OVERFLOW | BLOCKED | ERROR |
|----------:|-----:|----------:|--------------:|---------:|--------:|------:|
| 200 | 23 | 8 | 5 | 0 | 3 | 7 |
| 202 | 3 | 0 | 1 | 0 | 0 | 2 |
| 403 | 13 | 0 | 4 | 1 | 0 | 8 |
| 406 | 1 | 0 | 0 | 0 | 0 | 1 |
| 418 | 1 | 0 | 0 | 0 | 0 | 1 |

Key observations:

- **HTTP 200 does not guarantee agent readability.** 10 of 23 HTTP-200 URLs still produced `ERROR` or `BLOCKED` for Claude — bioRxiv, OSF, HAL, DIVA, Europe PMC, F1000Research, and OpenReview all serve 200 to curl yet block or break the agent fetch (JS-only rendering, session checks, or CDN-level fingerprinting).
- **HTTP 403 does not always stop the agent.** 5 of 13 HTTP-403 URLs still yielded content: Zenodo (both records, `ABSTRACT_ONLY` and `OVERFLOW`), PREPRINTS.org, SSRN and PhilArchive (`ABSTRACT_ONLY`). SSRN and PhilArchive serve a Cloudflare challenge even to curl_cffi, yet Claude's fetcher gets the abstract page. The agent's fetch tool apparently uses different headers or routing that bypasses the curl-level block.
- **HTTP 418** (I'm a teapot) from the IEEE stamp PDF endpoint is a deliberate bot-deflection signal.
- **HTTP 406** from eLife indicates a content-negotiation failure.

### Is `curl_cffi` a workaround for the 403s?

[`curl_cffi`](https://github.com/lexiforest/curl_cffi) impersonates a real
browser's TLS/JA3 fingerprint and HTTP/2 header order, not just the
`User-Agent` string, which is what most anti-bot fingerprinting (Cloudflare,
Akamai, etc.) actually keys off. Tested against the 12 baseline-403 URLs
(scripts: [`cffi_requests_test.py`](cffi_requests_test.py),
[`cffi_isolation_test.py`](cffi_isolation_test.py); full writeup:
[`cffi_requests_report.md`](cffi_requests_report.md)):

- **Partial workaround: 5 of 12 (42%) flip to non-403** (as of 2026-11-28) —
  medRxiv, PREPRINTS.org, PeerJ, TechRxiv, ChemRxiv.
- **Not universal.** SSRN, PhilArchive, ResearchGate, and ACM DL (abstract
  and PDF) stay 403 (or 429) across every impersonation profile tried
  (`chrome124`, `chrome131`, `firefox133`, `safari184`) — consistent with a
  JS/managed-challenge gate that curl_cffi can't solve since it doesn't
  execute JavaScript. ACM DL serves a site-wide Cloudflare challenge
  (`cf-mitigated: challenge`, even on `https://dl.acm.org/`), from a KTH and
  a residential IP alike.
- **Profile choice matters.**
  Zenodo's WAF specifically blocks curl_cffi's `chrome124` fingerprint
  (reproducible) while accepting `firefox133`.
- **Shrinking.** On 2026-12-12 TechRxiv and ChemRxiv also serve a
  Cloudflare challenge to every curl_cffi profile, so only medRxiv,
  PREPRINTS.org and PeerJ (with `firefox133`) still flip.

### Can a headless challenge solver get past Cloudflare?

15 of the 41 URLs are behind Cloudflare today (2026-12-12), and 9 of them
challenge curl_cffi on every profile: bioRxiv HTML, SSRN, TechRxiv,
ChemRxiv, PhilArchive, CORE, ACM DL abstract and PDF, ResearchGate. We ran
[FlareSolverr](https://github.com/FlareSolverr/FlareSolverr) and
[Byparr](https://github.com/ThePhaseless/Byparr) on them 4 times each
(script: [`cloudflare_solver_test.py`](cloudflare_solver_test.py); writeup:
[`cloudflare_solver_report.md`](cloudflare_solver_report.md)):

- **Together they pass 8 of 9 at least once; ResearchGate never.**
- **Byparr is the stronger solver** (bioRxiv 4/4, TechRxiv 3/4).
  FlareSolverr mostly times out, but it is the one that passes ACM DL
  abstract (4/4) and Europe PMC.
- **Flaky**: the same URL flips between pass and timeout from one run to the next.
- **No PDF bytes**: both return the browser's PDF viewer, not the file.
- **Not a superset of curl_cffi**: medRxiv blocks both headless browsers but
  serves curl_cffi.
- SSRN, PhilArchive and CORE were measured first on dead fixtures (the
  page behind the challenge was "removed", "not found", or a 404). They were
  replaced by live papers and re-measured: Byparr passes all three 4/4,
  FlareSolverr 0/4. CORE's reader page loads, but its PDF text arrived in
  only 1 of 4 runs.

## Contacted Platforms

The following platforms were contacted about AI-agent accessibility:

| Platform | Contact email |
|----------|---------------|
| bioRxiv / medRxiv | `biorxiv@openrxiv.org` |
| SSRN | `support@ssrn.com` |
| TechRxiv | `help@techrxiv.org` |
| ChemRxiv | `support@chemrxiv.org` |
| OSF Preprints | `support@osf.io` |
| HAL | `hal.support@ccsd.cnrs.fr` |
| IEEE | `onlinesupport@ieee.org`, `ieeeai@ieee.org`  |
| ACM DL | `dl-team@hq.acm.org` |
| Zenodo | Web form |

## Notes On Interpretation

- These results are **agent-surface specific**, not universal truths about the domains.
- A site can be legally open access and still be practically unreadable to agents.
- `BLOCKED` and `ERROR` are both failures from a user point of view; the distinction matters because `BLOCKED` usually implies deliberate infrastructure friction rather than incidental parsing/runtime failure.
- The `GitHub Pages` row is a useful control: generic static pages are very easy for agents to read even when they are not formal paper hosts.
- **Google Scholar is readable.** A `WebFetch` call to `https://scholar.google.com/scholar?q=test` returned live search results (article titles, result counts, filter UI) without hitting a CAPTCHA or block page. This is notable because Scholar aggressively rate-limits scrapers; the Claude web-fetch surface apparently bypasses that friction, at least for low-volume queries.

## Reproducing The Experiments

The Claude harness is the script [`test_webfetch_providers.py`](/home/martin/workspace/prototypes/webfetch-papers/test_webfetch_providers.py). It reads a Claude session token from `~/.claude/.credentials.json`, calls `web_fetch_20260209` for each URL in `TESTS`, and writes results to [`webfetch_preprint_status.json`](/home/martin/workspace/prototypes/webfetch-papers/webfetch_preprint_status.json).

Requirements:

```bash
pip install anthropic
```

Run:

```bash
python3 test_webfetch_providers.py
python3 test_webfetch_providers.py --match ssrn   # re-run matching rows, keep the others
```

## Reproducing The Codex Dataset

The Codex harness is [`test_codex_web_access.py`](/home/martin/workspace/prototypes/webfetch-papers/test_codex_web_access.py). It runs the shared URL matrix through local `Codex CLI` web access via `codex exec --search` and writes normalized results to [`codex_web_status.json`](/home/martin/workspace/prototypes/webfetch-papers/codex_web_status.json).

Requirements:

```bash
npx @openai/codex --version
```

Run:

```bash
python3 test_codex_web_access.py
```

Useful partial reruns:

```bash
python3 test_codex_web_access.py --match arxiv --limit 3
python3 test_codex_web_access.py --match openreview
```

With `--match` or `--limit`, the rows run replace the same rows in the output, and the others are kept.

Notes:

- The Codex runner uses the local CLI surface with `--search`, not the manual interactive workflow used to produce the first repo snapshot.
- Because Codex web behavior can vary by model, auth state, and product surface, reruns should be treated as time-stamped measurements of this specific harness.
