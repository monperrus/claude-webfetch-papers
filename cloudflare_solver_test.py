#!/usr/bin/env python3
"""
Which URLs of the shared matrix sit behind Cloudflare today, and can a
headless-browser challenge solver (FlareSolverr, Byparr) get past them?

For every URL in TESTS:
  1. curl_cffi (firefox133, then chrome131) records the HTTP code and the
     Cloudflare markers in the response: `server: cloudflare`, `cf-ray`,
     `cf-mitigated: challenge`, and challenge-page text in the body.
  2. Each solver is asked to fetch the URL through its FlareSolverr-compatible
     `POST /v1` API (`cmd: request.get`); we record its status, final URL,
     page title, HTML length, and whether the returned HTML is still a
     challenge/block page.

Both solvers must already run locally, e.g.:
  docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
  docker run -d --name byparr       -p 8192:8191 ghcr.io/thephaseless/byparr:latest
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from curl_cffi import requests as cffi_requests

from paper_access_common import TESTS

OUT_FILE = Path(__file__).parent / "cloudflare_solver_status.json"
SOLVERS = {
    "flaresolverr": "http://localhost:8191/v1",
    "byparr": "http://localhost:8192/v1",
}
PROFILES = ("firefox133", "chrome131")
TIMEOUT = 25
SOLVER_TIMEOUT_MS = 60000

# Text that only appears on a block/challenge page, not on a paper page.
# (`challenge-platform` / `cf-chl-` are not used: Cloudflare injects that
# script into pages it lets through, too.)
CHALLENGE_RE = re.compile(
    r"<title>\s*(Just a moment\.\.\.|Verifying…|researchgate\.net)\s*</title>|"
    r"Attention Required! \| Cloudflare|Verify you are human|"
    r"Enable JavaScript and cookies to continue|Sorry, you have been blocked|"
    r"Pardon Our Interruption",
    re.IGNORECASE,
)
TAG_RE = re.compile(r"<script.*?</script>|<style.*?</style>|<[^>]+>", re.IGNORECASE | re.DOTALL)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def title_of(html: str) -> str | None:
    m = TITLE_RE.search(html or "")
    return " ".join(m.group(1).split())[:120] if m else None


def probe_cffi(url: str) -> dict:
    out = {}
    for prof in PROFILES:
        try:
            r = cffi_requests.get(url, impersonate=prof, timeout=TIMEOUT, allow_redirects=True)
            h = {k.lower(): v for k, v in r.headers.items()}
            body = r.text[:200000] if "pdf" not in (h.get("content-type") or "") else ""
            out[prof] = {
                "http_code": r.status_code,
                "server": h.get("server"),
                "cf_ray": "cf-ray" in h,
                "cf_mitigated": h.get("cf-mitigated"),
                "content_type": h.get("content-type"),
                "length": len(r.content),
                "challenge_text": bool(CHALLENGE_RE.search(body)),
                "title": title_of(body),
            }
        except Exception as e:  # noqa: BLE001
            out[prof] = {"error": f"{type(e).__name__}: {e}"[:200]}
    return out


def text_chars(html: str) -> int:
    """Length of the visible text, a proxy for "paper body" vs "abstract"."""
    return len(" ".join(TAG_RE.sub(" ", html).split()))


def probe_solver(endpoint: str, url: str, save: Path | None) -> dict:
    try:
        r = requests.post(
            endpoint,
            json={"cmd": "request.get", "url": url, "maxTimeout": SOLVER_TIMEOUT_MS},
            timeout=SOLVER_TIMEOUT_MS / 1000 + 30,
        )
        d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
    sol = d.get("solution") or {}
    html = sol.get("response") or ""
    if not isinstance(html, str):
        html = json.dumps(html)
    if save:
        save.write_text(html)
    return {
        "ok": d.get("status") == "ok",
        "api_http_code": r.status_code,
        "message": (d.get("message") or "")[:200],
        "http_code": sol.get("status"),
        "final_url": sol.get("url"),
        "title": title_of(html),
        "length": len(html),
        "text_chars": text_chars(html),
        "challenge_text": bool(CHALLENGE_RE.search(html)),
        "cf_clearance": any(c.get("name") == "cf_clearance" for c in sol.get("cookies") or []),
    }


def behind_cloudflare(cffi: dict) -> bool:
    return any(
        (p.get("server") or "").lower() == "cloudflare" or p.get("cf_ray")
        for p in cffi.values()
    )


def cf_challenged(cffi: dict) -> bool:
    return all(
        p.get("cf_mitigated") == "challenge"
        or (p.get("http_code") in (403, 429, 503) and p.get("challenge_text"))
        for p in cffi.values()
    )


def run_one(test: tuple, save_dir: Path | None) -> dict:
    provider, label, url, _desc = test
    slug = re.sub(r"\W+", "_", f"{provider}_{label}")
    cffi = probe_cffi(url)
    with ThreadPoolExecutor(len(SOLVERS)) as ex:
        futs = {n: ex.submit(
            probe_solver, ep, url, save_dir / f"{slug}.{n}.html" if save_dir else None) for n, ep in SOLVERS.items()}
        solvers = {n: f.result() for n, f in futs.items()}
    rec = {
        "provider": provider,
        "url_label": label,
        "url": url,
        "behind_cloudflare": behind_cloudflare(cffi),
        "cf_challenge_for_cffi": cf_challenged(cffi),
        "cffi": cffi,
        "solvers": solvers,
    }
    marks = " ".join(
        f"{n}={s.get('http_code')}{'/CHAL' if s.get('challenge_text') else ''}{'' if s.get('ok') else '/ERR'}"
        for n, s in solvers.items()
    )
    cf = "CF" if rec["behind_cloudflare"] else "--"
    ch = "challenge" if rec["cf_challenge_for_cffi"] else ""
    codes = "/".join(str(p.get("http_code")) for p in cffi.values())
    print(f"{cf} {provider:18} {label:16} cffi={codes:8} {ch:9} {marks}", flush=True)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--match", help="substring filter on provider/url_label")
    ap.add_argument("--out", type=Path, help=f"JSON output (default {OUT_FILE.name}, "
                    "not written with --match unless --out is given)")
    ap.add_argument("--save-dir", type=Path, help="save each solver's HTML here")
    args = ap.parse_args()
    if args.save_dir:
        args.save_dir.mkdir(parents=True, exist_ok=True)
    tests = TESTS
    if args.match:
        m = args.match.lower()
        tests = [t for t in tests if m in t[0].lower() or m in t[1].lower()]
    results = [run_one(t, args.save_dir) for t in tests]
    out = args.out or (None if args.match else OUT_FILE)
    if out:
        out.write_text(json.dumps({
            "date": dt.date.today().isoformat(),
            "profiles": PROFILES,
            "solvers": list(SOLVERS),
            "results": results,
        }, indent=2) + "\n")


if __name__ == "__main__":
    main()
