# Progress log

Update at least weekly. Newest entry first. Link commits/issues/PRs. Never rewrite past entries.

## Week 1: 2026-12-10

**Completed**
- Created repository structure, project proposal (`docs/proposal.md`), backlog, README, CI workflow. (Sai Ram)
- Safe AST parser with line ranges, docstrings, calls, imports and file SHA-256; exclude rules for secrets and venvs; size limits. (Sai Ram)
- BM25 keyword baseline with identifier splitting and kind/path/package filters; RRF hybrid scaffold; evaluation script (MRR@10, Recall@1/5/10, latency). (Sai Ram)
- 17 automated tests incl. "never executes indexed code", syntax-error recovery, secret exclusion, clean project removal. (Sai Ram)

**Experiments / results**
- Sample fixture repo (4 queries, smoke test only, not a real benchmark): BM25 MRR@10 = 1.0. Real numbers come from CodeSearchNet and unseen repos in week 2–3.

**Design decisions**
- Index symbols (functions/classes/methods), not whole files, so every result has an exact line range.
- Recall@K reported as "at least one relevant symbol in top K" (success@K); full recall also computed by `metrics.recall_at_k`.
- No third-party dependencies in the core; embeddings and datasets are optional extras.

**Obstacles / fixes**
- Original CodeSearchNet S3 links are unreliable; switched to the Hugging Face Parquet mirror.

**Next week**
- Team confirmed: Yashwanth Gummala (lead), Sai Ram Venkat Devineni, Nikhil Sai Prabhath Pinnaka. Confirm responsibilities; pick 3 unseen evaluation repos and pin commits.
- Run CodeSearchNet subset baseline (BM25) and first embedding model; cache vectors.
- Write first 20 product queries; second member maps relevance independently.
