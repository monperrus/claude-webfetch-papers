#!/usr/bin/env python3
"""
Isolate *why* curl_cffi bypasses some HTTP 403s: is it the JA3/TLS
fingerprint impersonation, or just sending realistic browser headers?

For each URL that was HTTP 403 under naive curl, fetch it three ways:
  1. plain `requests` with only a UA string (mimics the curl baseline)
  2. plain `requests` with a full realistic browser header set, but the
     stock Python/OpenSSL TLS stack (no JA3 impersonation)
  3. `curl_cffi.requests` with chrome124 impersonation (headers + JA3/TLS)

If (2) already fixes it, the block is header-based (trivial to defeat).
If only (3) fixes it, the block is fingerprinting the TLS layer, and
curl_cffi's impersonation is doing real work that plain `requests` cannot.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import requests as plain_requests
from curl_cffi import requests as cffi_requests

BASELINE_FILE = Path(__file__).parent / "webfetch_preprint_status.json"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

TIMEOUT = 20


def code_of(fn):
    try:
        resp = fn()
        return resp.status_code
    except Exception as e:  # noqa: BLE001
        return f"ERR:{type(e).__name__}"


def main() -> None:
    data = json.loads(BASELINE_FILE.read_text())
    urls_403 = [
        (r["provider"], r["url_label"], r["url"])
        for r in data["results"]
        if r.get("curl_http_code") == 403
    ]

    print(f"{'provider/label':40}  {'bare-UA':>10}  {'full-headers':>13}  {'curl_cffi':>10}")
    for provider, label, url in urls_403:
        bare = code_of(lambda: plain_requests.get(
            url, headers={"User-Agent": "Mozilla/5.0"}, timeout=TIMEOUT, allow_redirects=True
        ))
        time.sleep(0.5)
        full = code_of(lambda: plain_requests.get(
            url, headers=BROWSER_HEADERS, timeout=TIMEOUT, allow_redirects=True
        ))
        time.sleep(0.5)
        cffi = code_of(lambda: cffi_requests.get(
            url, impersonate="chrome124", timeout=TIMEOUT, allow_redirects=True
        ))
        time.sleep(0.5)
        tag = f"{provider}/{label}"
        print(f"{tag:40}  {str(bare):>10}  {str(full):>13}  {str(cffi):>10}")


if __name__ == "__main__":
    main()
