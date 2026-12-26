# Prioritized feature backlog

Priority: P0 = needed for the next tag, P1 = needed for v1.0, P2 = stretch.
Keep each item mirrored as a GitHub issue; fill in the link, owner and dates.

| # | Pri | Item | Acceptance criteria | Milestone | Owner | Issue/PR | Opened | Done |
|---|-----|------|--------------------|-----------|-------|----------|--------|------|
| 1 | P0 | Safe AST parser | Extracts functions/classes/methods with path, start/end line, docstring, calls, imports, file hash; test proves code is never executed; syntax errors reported, not fatal | v0.1 | Sai Ram | | 2026-12-10 | 2026-12-10 |
| 2 | P0 | Exclude rules and limits | `.env`, keys, `*secret*`, venvs, `.git` excluded; files over size limit skipped with reason | v0.1 | Sai Ram | | 2026-12-10 | 2026-12-10 |
| 3 | P0 | BM25 baseline | Identifier-split BM25 over name/signature/docstring/path; returns `path:start-end`; filters by kind/path/package | v0.1 | Sai Ram | | 2026-12-10 | 2026-12-10 |
| 4 | P0 | CodeSearchNet Python prep | Script downloads subset, strips docstrings from code, keeps repo splits, removes train duplicates from test; data git-ignored | v0.1 | | | | |
| 5 | P0 | Embedding retriever + cache | Pretrained CPU model; vectors cached on disk keyed by symbol hash; re-run encodes 0 unchanged symbols | v0.1 | | | | |
| 6 | P0 | v0.1 baseline report | BM25 vs embedding vs hybrid on CSN subset and first 20 product queries: MRR@10, Recall@1/5/10, p50/p95 latency, indexing time, disk size | v0.1 | | | | |
| 7 | P0 | Product benchmark ≥ 60 queries | ≥ 3 unseen pinned repos; queries written by one member, relevance mapped by another; includes misleading and "not found" queries | v0.2 | | | | |
| 8 | P0 | SQLite symbol store + workspace | Import / list / refresh / remove projects; ingestion health shown; remove deletes all project files | v0.2 | | | | |
| 9 | P0 | Incremental re-indexing | Only files with changed hash are re-parsed and re-embedded; renamed function found under new name, old name gone | v0.2 | | | | |
| 10 | P0 | Call/import graph navigation | Caller/callee links for each symbol resolve to indexed symbols; package → module → symbol tree | v0.2 | | | | |
| 11 | P0 | Web UI (search + code view) | Search box with filters, results with snippets and `path:lines`, click-through to code view | v0.2 | | | | |
| 12 | P0 | Journey tests J1–J4, J6 | Scripted in `tests/journeys/`, pass in CI | v0.2 | | | | |
| 13 | P1 | Grounded explainer | LLM sees only retrieved code; every citation validated against store; abstains below score threshold; shows confidence | v1.0 | | | | |
| 14 | P1 | Citation validity metric | Automatic check; 100% valid after validation; pre-validation rate reported | v1.0 | | | | |
| 15 | P1 | Investigation notebook | Query history, pins, notes persist across restarts; journey J5 passes | v1.0 | | | | |
| 16 | P1 | Relevance feedback | Thumbs up/down stored per project; shown in notebook | v1.0 | | | | |
| 17 | P1 | Robustness suite | Large files, renamed functions, missing symbols, non-UTF-8, misleading queries all tested | v1.0 | | | | |
| 18 | P1 | Usability review (≥ 3 outside users) | Difficulties logged as issues; ≥ 1 improvement shipped or justified decision documented | v1.0 | | | | |
| 19 | P1 | Faithfulness evaluation | ≥ 30 explanations labelled by 2 members; supported-claim rate and agreement reported | v1.0 | | | | |
| 20 | P2 | Multi-step architecture questions | Decompose question, retrieve per step, combined answer with citations | v1.0 | | | | |
| 21 | P2 | Graph-aware re-ranking | Boost neighbours of top hits; measured gain on architecture queries | v1.0 | | | | |
