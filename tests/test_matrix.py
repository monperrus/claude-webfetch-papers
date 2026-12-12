"""Invariants of the shared URL matrix."""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from paper_access_common import TESTS, expected_status  # noqa: E402

# Providers allowed to lack a full-text URL, each with the reason.
FULL_TEXT_GAPS = {
    "ResearchGate": "full-text URLs carry a hash only shown on the page, which blocks every "
                    "client we have (curl_cffi, FlareSolverr, Byparr) as of 2026-12-12",
}


def test_every_provider_has_a_full_text_url() -> None:
    labels = defaultdict(list)
    for provider, label, _url, _desc in TESTS:
        labels[provider].append(label)
    missing = sorted(
        p for p, ls in labels.items()
        if p not in FULL_TEXT_GAPS and all(expected_status(label) != "FULL_TEXT" for label in ls)
    )
    assert not missing, f"providers without a full-text (PDF/HTML/page/reader) URL: {missing}"


def test_gaps_are_still_gaps() -> None:
    for provider in FULL_TEXT_GAPS:
        rows = [t for t in TESTS if t[0] == provider]
        assert rows, f"{provider} is listed in FULL_TEXT_GAPS but not in TESTS"
        assert all(expected_status(t[1]) != "FULL_TEXT" for t in rows), \
            f"{provider} now has a full-text URL: drop it from FULL_TEXT_GAPS"


def test_keys_are_unique() -> None:
    keys = [(t[0], t[1]) for t in TESTS]
    assert len(keys) == len(set(keys))
