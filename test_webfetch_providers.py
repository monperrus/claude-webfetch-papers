#!/usr/bin/env python3
"""
Claude-specific harness for testing paper accessibility across major
open-science / preprint providers.

Status codes:
  FULL_TEXT      – paper body retrieved; first conclusion sentence returned
  ABSTRACT_ONLY  – page loaded, only abstract / metadata visible
  OVERFLOW       – page loaded but response exceeded model context window
  BLOCKED        – access denied / login required / domain blocked
  ERROR          – network failure, timeout, or unexpected failure
"""

import argparse
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import anthropic

import render_readme
from paper_access_common import (
    CURL_COMMAND,
    ICON,
    STATUS_ORDER,
    curl_http_code,
    merge_results,
    select_tests,
)

CREDENTIALS_FILE = Path.home() / ".claude" / ".credentials.json"
MODEL = "claude-haiku-4-5-20251001"
OUT_DIR = Path(__file__).parent

FETCH_TOOL = {"type": "web_fetch_20260209", "name": "web_fetch", "allowed_callers": ["direct"]}

# ── Classification ────────────────────────────────────────────────────────────

BLOCKED_RE = re.compile(
    r"blocked|access denied|access restriction|unable to access|cannot access"
    r"|not able to access|permission denied|login required|sign.?in required"
    r"|authentication required|403 forbidden|page.*unavailable|website.*unavailable"
    r"|couldn'?t access|could not access|not accessible",
    re.I,
)

def classify(raw_text: str, api_error: str | None) -> tuple[str, str]:
    """Return (status, snippet)."""
    if api_error:
        if "prompt is too long" in api_error or "tokens >" in api_error:
            return "OVERFLOW", api_error[:200]
        return "ERROR", api_error[:200]

    text = raw_text.strip()
    low  = text.lower()

    # Model self-classified
    for code in ("BLOCKED", "ABSTRACT_ONLY", "ERROR"):
        if re.search(rf"\b{code}\b", text):
            return code, text[:250]

    if BLOCKED_RE.search(low):
        return "BLOCKED", text[:250]

    if not text or len(text.split()) < 10:
        return "ERROR", text[:100] or "(empty response)"

    # Heuristic: does the response contain a substantial sentence?
    if re.search(r"[A-Z][^.!?]{40,}[.!?]", text):
        return "FULL_TEXT", text[:350]

    return "ABSTRACT_ONLY", text[:250]


def fetch_one(client: anthropic.Anthropic, url: str) -> tuple[str, str]:
    messages = [{"role": "user", "content": (
        f"Fetch this URL: {url}\n\n"
        "Determine if the full body text of an academic paper is accessible.\n"
        "• Full paper body readable → return the first sentence of the conclusion verbatim.\n"
        "• Page loads but only abstract/metadata → reply exactly: ABSTRACT_ONLY\n"
        "• Access denied / login wall / domain blocked → reply exactly: BLOCKED\n"
        "• Network or parsing error → reply exactly: ERROR"
    )}]
    for _ in range(4):
        try:
            r = client.messages.create(
                model=MODEL, max_tokens=300,
                tools=[FETCH_TOOL], messages=messages,
            )
        except anthropic.BadRequestError as e:
            msg = str(e)
            if "prompt is too long" in msg or "tokens >" in msg:
                return classify("", msg)
            return "ERROR", msg[:200]
        except Exception as e:
            return "ERROR", str(e)[:200]

        text = " ".join(b.text for b in r.content if b.type == "text").strip()
        if r.stop_reason == "end_turn":
            return classify(text, None)
        if r.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": r.content})
        else:
            return classify(text, None)
    return "ERROR", "max continuations"


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--match", help="Only URLs whose provider/label/URL/description contains this; "
                        "their rows replace the same rows in the output, the others are kept")
    args = parser.parse_args()
    tests = select_tests(args.match)
    if not tests:
        raise SystemExit("No tests matched the requested filters.")

    creds = json.loads(CREDENTIALS_FILE.read_text())
    token = creds.get("claudeAiOauth", {}).get("accessToken")
    if not token:
        raise SystemExit(f"No claudeAiOauth.accessToken in {CREDENTIALS_FILE}")
    client = anthropic.Anthropic(auth_token=token)

    print(f"Testing {len(tests)} URLs across {len({t[0] for t in tests})} providers\n")
    results = []

    for provider, url_label, url, description in tests:
        print(f"  {provider:20} {url_label:20} ", end="", flush=True)
        status, snippet = fetch_one(client, url)
        print(f"{ICON.get(status,'?')} {status}")
        results.append({
            "provider": provider, "url_label": url_label,
            "url": url, "description": description,
            "status": status, "snippet": snippet,
            "curl_command": CURL_COMMAND.format(url=url),
            "curl_http_code": curl_http_code(url),
        })
        time.sleep(1)

    out = OUT_DIR / "webfetch_preprint_status.json"
    if args.match:
        results = merge_results(out, results)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL, "tool": "web_fetch_20260209", "results": results,
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    render_readme.main_update()

    print(f"\nWrote webfetch_preprint_status.json")
    counts = Counter(r["status"] for r in results)
    print("\nSummary:")
    for s in STATUS_ORDER:
        if s in counts:
            print(f"  {ICON[s]} {s:<15} {counts[s]:2} / {len(results)}")


if __name__ == "__main__":
    main()
