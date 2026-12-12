# webfetch-papers

- README.md's Per-URL Comparison and Summary Counts tables are generated: never edit them by hand.
  The per-URL table is ordered by availability (most available first). After changing
  `webfetch_preprint_status.json` or `codex_web_status.json`, run `python3 render_readme.py`
  (the harnesses do it themselves); `python3 render_readme.py --check` exits 1 if a table is stale.
- A URL label in `paper_access_common.TESTS` says what the page holds: `abstract page…` (only
  metadata and abstract by design, so `ABSTRACT_ONLY` is the complete result, shown ✅),
  `full-text page|HTML|reader`, or a `PDF…` label. Never use an ambiguous label such as "article page".
- The matrix holds only scholarly paper hosts, each URL pointing to a real paper. Every provider has at
  least one full-text URL (PDF and/or HTML); `pytest tests` enforces it, with the documented exceptions in
  `tests/test_matrix.py` `FULL_TEXT_GAPS`.
