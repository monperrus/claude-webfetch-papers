# webfetch-papers

- README.md's Per-URL Comparison table is generated: never edit it by hand. It is ordered by
  availability (most available first). After changing `webfetch_preprint_status.json` or
  `codex_web_status.json`, run `python3 render_readme.py` (the harnesses do it themselves);
  `python3 render_readme.py --check` exits 1 if the table is stale.
