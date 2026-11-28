#!/usr/bin/env python3
"""
Test whether curl_cffi's browser-impersonating `requests` shim is a valid
workaround for the HTTP 403s seen with a naive curl request.

curl_cffi impersonates a real browser's TLS/JA3 fingerprint and HTTP/2
header order/casing (not just the User-Agent string), which is what most
anti-bot fingerprinting (Cloudflare, Akamai, etc.) actually keys off.

Baseline (naive curl -A "Mozilla/5.0") HTTP codes come from
webfetch_preprint_status.json. This script re-requests every URL in the
shared TESTS matrix via curl_cffi.requests with an impersonated Chrome
fingerprint and compares the resulting status code against that baseline.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from curl_cffi import requests as cffi_requests

from paper_access_common import TESTS

BASELINE_FILE = Path(__file__).parent / "webfetch_preprint_status.json"
OUT_FILE = Path(__file__).parent / "cffi_requests_status.json"

IMPERSONATE = "chrome124"
TIMEOUT = 20


def load_baseline() -> dict[str, int | None]:
    data = json.loads(BASELINE_FILE.read_text())
    return {r["url"]: r.get("curl_http_code") for r in data["results"]}


def fetch(url: str) -> dict:
    try:
        resp = cffi_requests.get(
            url,
            impersonate=IMPERSONATE,
            timeout=TIMEOUT,
            allow_redirects=True,
        )
        return {
            "http_code": resp.status_code,
            "final_url": resp.url,
            "content_length": len(resp.content),
            "error": None,
        }
    except Exception as e:  # noqa: BLE001 - record any curl_cffi failure
        return {
            "http_code": None,
            "final_url": None,
            "content_length": None,
            "error": f"{type(e).__name__}: {e}",
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--match", help="substring filter on provider/url_label")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    baseline = load_baseline()

    tests = TESTS
    if args.match:
        m = args.match.lower()
        tests = [t for t in tests if m in t[0].lower() or m in t[1].lower()]
    if args.limit:
        tests = tests[: args.limit]

    results = []
    for provider, url_label, url, _desc in tests:
        curl_code = baseline.get(url)
        r = fetch(url)
        r.update(
            {
                "provider": provider,
                "url_label": url_label,
                "url": url,
                "curl_http_code": curl_code,
            }
        )
        results.append(r)

        flip = ""
        if curl_code == 403 and r["http_code"] and r["http_code"] != 403:
            flip = "  <-- 403 BYPASSED"
        elif curl_code == 403 and r["http_code"] == 403:
            flip = "  (still 403)"
        print(
            f"[curl {curl_code}] -> [cffi {r['http_code']}]  "
            f"{provider} / {url_label}{flip}"
        )
        time.sleep(0.5)

    OUT_FILE.write_text(json.dumps({"impersonate": IMPERSONATE, "results": results}, indent=2))
    print(f"\nWrote {len(results)} results to {OUT_FILE.name}")

    # Summary of the 403 subset specifically.
    was_403 = [r for r in results if r["curl_http_code"] == 403]
    bypassed = [r for r in was_403 if r["http_code"] and r["http_code"] != 403]
    print(f"\n403 baseline: {len(was_403)} URLs")
    print(f"Bypassed by curl_cffi ({IMPERSONATE}): {len(bypassed)}")
    for r in bypassed:
        print(f"  {r['provider']} / {r['url_label']}: 403 -> {r['http_code']}")
    still_403 = [r for r in was_403 if r["http_code"] == 403]
    print(f"Still 403: {len(still_403)}")
    for r in still_403:
        print(f"  {r['provider']} / {r['url_label']}")
    errored = [r for r in was_403 if r["error"]]
    if errored:
        print(f"curl_cffi errors on former-403 URLs: {len(errored)}")
        for r in errored:
            print(f"  {r['provider']} / {r['url_label']}: {r['error']}")


if __name__ == "__main__":
    main()
