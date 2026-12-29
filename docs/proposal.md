# CodeMap: Semantic Source-Code Navigator (Project Proposal)

**Course:** DSC 120A, Generative AI Projects
**Team:** Member A (Sai Ram Venkat Devineni), Member B (Yashwanth Gummala, team lead), Member C (Nikhil Sai Prabhath Pinnaka)
**Proposal date:** 2026-12-10
**Repository:** `https://github.com/Gummallayashwabth/-CodeMap_Semantic_Source_Code_Navigator`

---

## 1. Problem statement

When developers join a team or inherit a codebase, they lose hours finding where things happen:
"Where is input validation implemented?", "Which function opens the database connection?".
`grep` only matches exact words, so it misses code that uses different vocabulary from the
question (for example *"authenticate"* vs. `check_credentials`). Chat assistants can answer in
natural language but often **invent** functions or file paths that do not exist.

**CodeMap** lets a developer import a Python repository, ask questions in natural language, and get
a ranked list of real functions and classes with **exact file paths and line ranges**. Every
explanation is grounded in retrieved code and cites line ranges; if nothing relevant is found, the
system says so instead of guessing.

## 2. Intended users

| User | Need | What success looks like |
|------|------|-------------------------|
| **New team member / intern** (primary) | Orient in an unfamiliar Python repo quickly | Finds the right function in the top 5 results for most questions, within a few seconds |
| **Maintainer doing a code review or refactor** | Find all callers/callees of a function, locate related code | Can follow caller/callee links and save an investigation |
| **Student reading open-source code** | Understand how a library is structured | Gets a navigable structure (packages → files → symbols) and cited explanations |

Out of scope: non-Python languages, code generation/editing, running or debugging user code.

## 3. Functional requirements

Priority: **M** = must (v0.1/v0.2), **S** = should (v1.0), **C** = could (stretch).

| ID | Requirement | Priority | Milestone |
|----|-------------|----------|-----------|
| F1 | Import a Python repository from a local folder or git URL, or a CodeSearchNet Python subset | M | v0.1 |
| F2 | Parse functions, classes, methods, docstrings, source paths and line ranges with Python's `ast` (no execution) | M | v0.1 |
| F3 | Build a keyword (BM25) index over symbols | M | v0.1 |
| F4 | Build a learned-embedding index with a pretrained, CPU-friendly code embedding model; cache vectors on disk | M | v0.1 |
| F5 | Retrieve and rank code from natural-language queries through one common `Retriever` interface (lexical / semantic / hybrid) | M | v0.1 → v0.2 |
| F6 | Query filters: package, file glob, symbol type (function/class/method) | M | v0.2 |
| F7 | Show matching snippets with exact `path:start-end` references | M | v0.2 |
| F8 | Extract call and import relations; show caller/callee links and a navigable tree (package → module → symbol) | M | v0.2 |
| F9 | Project workspace: import, index, refresh, remove repositories; show ingestion health (files parsed, files skipped, parse errors, index size) | M | v0.2 |
| F10 | Incremental re-indexing: detect changed files by content hash, re-index only those, invalidate stale results | M | v0.2 |
| F11 | Explanation pane: an LLM explains selected code using only retrieved snippets, cites line ranges, shows a confidence level, and refuses when evidence is weak | S | v0.2 → v1.0 |
| F12 | Multi-step architecture questions (decompose → retrieve per step → combine with citations) | S | v1.0 |
| F13 | Relevance feedback (thumbs up/down) on results, stored per project | S | v1.0 |
| F14 | Saved investigation notebook: query history, pinned results, links and annotations, persisted across sessions | S | v1.0 |
| F15 | Input validation everywhere (empty queries, bad paths, non-Python repos, oversize uploads) with clear, recoverable errors | M | v0.2 |

## 4. Non-functional requirements

| ID | Requirement | How we verify |
|----|-------------|---------------|
| N1 | **Never fabricate functions or paths.** Every cited symbol must exist in the index at the cited lines | Automated citation validator; citation-validity metric in evaluation |
| N2 | **Never execute imported code.** Parsing uses `ast.parse` only; no `import`, `exec`, `eval`, or `setup.py` runs | Unit test with a fixture file that would create a file / exit if executed |
| N3 | Preserve source revision (git commit or file SHA-256), path and line offsets for every indexed symbol | Schema test |
| N4 | Exclude secrets and sensitive files by configuration (`.env`, `*.pem`, `id_rsa*`, `secrets.*`, `.git/`, virtualenvs) | Unit test on exclude rules |
| N5 | Upload/import limits (max files, max file size, max repo size) and full cleanup when a project is removed | Integration test: remove → no files left in data dir |
| N6 | Cache embeddings; bounded memory (batching; float16/float32 numpy on disk) | Report peak RSS and disk growth |
| N7 | Report indexing time, disk growth and query latency (p50/p95) | Benchmark script output in evaluation report |
| N8 | Reproducible local startup (`pip install -e .`, one command to run), sample config **without secrets**, automated tests in CI | Fresh-clone check before each tag |
| N9 | Respect repository licenses; keep user code local; never commit datasets or API keys | `.gitignore`, license review below |
| N10 | Evaluation hygiene: split by **repository**, de-duplicate near-identical functions across splits | Dedup script + split report |
| N11 | Documented compute / API-cost budget | Section 10 |

## 5. Dataset access and license review

### 5.1 CodeSearchNet (benchmark corpus)
- **Source:** <https://github.com/github/CodeSearchNet>. The original S3 download links are no longer
  reliable; we use the Hugging Face mirror `code-search-net/code_search_net` (config `python`, Parquet
  files) through the `datasets` library.
- **Scope:** Python subset only (~412k functions with docstrings in train, plus valid/test).
  Useful fields: `repository_name`, `func_path_in_repository`, `func_name`, `whole_func_string`,
  `func_documentation_string`, `func_code_url` (contains the commit SHA).
- **License:** the CodeSearchNet project code is MIT. Each function comes from an open-source
  repository under its **own** license (the dataset card lists the license as "other"). We therefore:
  use it for research/evaluation only; never commit raw data or derived copies to GitHub; keep the
  `func_code_url` so each snippet can be traced to its source and license.
- **Usage:** (a) a large retrieval benchmark (docstring → code, with docstring removed from the
  indexed code to avoid trivial matching); (b) a pool of repositories from which we pick held-out
  "unseen" repos.

### 5.2 Product evaluation repositories (unseen)
At least **3 permissively licensed (MIT/BSD/Apache-2.0) Python repositories** of different sizes,
pinned to a commit, that do **not** appear in any data we tune on. Candidates (to confirm in week 1):
a small CLI tool (~2k LOC), a mid-size web library (~20k LOC), and a data/ML utility library.
We record repo URL, commit SHA and license in `eval/repos.toml`.

### 5.3 Models
- Embeddings: a pretrained open model run on CPU via `sentence-transformers`
  (candidates: `sentence-transformers/all-MiniLM-L6-v2` as a general baseline, and a code-specific
  model such as `jinaai/jina-embeddings-v2-base-code` or a UniXcoder/CodeT5+ embedding model).
  We check each model's license before use.
- Explanations: a hosted LLM API with a small budget, or a local small model. API keys live only in
  environment variables / `.env` (git-ignored).

## 6. Architecture

```mermaid
flowchart LR
    subgraph Ingest
        A[Repo folder / git URL / CodeSearchNet] --> B[Safe file walker<br/>excludes, size limits]
        B --> C[AST parser<br/>no execution]
        C --> D[(Symbol store<br/>SQLite: path, lines, hash,<br/>docstring, calls, imports)]
    end
    subgraph Index
        D --> E[BM25 keyword index]
        D --> F[Embedding encoder<br/>CPU, cached by hash]
        F --> G[(Vector index<br/>numpy / FAISS)]
        D --> H[Call / import graph]
    end
    subgraph Query
        Q[User query + filters] --> R{Retriever interface}
        R --> E
        R --> G
        R --> HY[Hybrid fusion<br/>RRF]
        HY --> RK[Ranked results<br/>path:start-end]
        RK --> X[Explainer LLM<br/>only retrieved code]
        X --> V[Citation validator<br/>drops invented symbols]
    end
    subgraph App
        UI[Web UI: workspace, search,<br/>code tree, explanation pane,<br/>notebook] --> Q
        V --> UI
        H --> UI
        UI --> N[(Notebook + feedback<br/>SQLite)]
    end
```

**Data flow summary.** Files are walked (honouring exclude rules), parsed with `ast` into symbol
records (path, qualified name, kind, start/end line, docstring, calls, imports, file hash). Records
feed a BM25 index, an embedding index (vectors cached by content hash so unchanged code is never
re-encoded), and a call graph. Queries go through a common `Retriever.search(query, k, filters)`
interface. Hybrid retrieval fuses BM25 and embedding rankings with Reciprocal Rank Fusion. The
explainer receives only retrieved snippets and must cite `path:start-end`; a validator checks
every citation against the symbol store before display.

**Planned stack:** Python 3.11+, `ast`, custom BM25 (or `rank-bm25`), `sentence-transformers`,
numpy (FAISS optional), SQLite, FastAPI + a simple web front end (or Streamlit for v0.2), pytest,
GitHub Actions.

## 7. Baseline and improved pipeline

| System | Description | Role |
|--------|-------------|------|
| **B0: BM25 keyword** | BM25 over identifiers (split `snake_case`/`camelCase`), docstrings and path tokens | Meaningful baseline |
| **S1: Embedding** | Pretrained code-embedding model, cosine similarity | Semantic retrieval |
| **S2: Hybrid** | RRF fusion of B0 + S1, plus symbol-type/path filters | Main improved pipeline |
| **S3: Hybrid + graph re-rank** (stretch) | Boost symbols connected via calls/imports to top hits | Improvement for architecture questions |
| **E: Grounded explainer** | LLM explanation restricted to retrieved code, with validated citations | Product feature, evaluated for faithfulness |

## 8. Evaluation plan

### 8.1 Benchmarks
1. **CodeSearchNet-Python (held-out test split):** docstring-as-query → function retrieval. Sample
   e.g. 1,000 queries over a candidate pool of the same repositories; docstrings stripped from code.
2. **CodeMap product benchmark (≥ 60 queries):** ≥ 3 unseen repos, ≥ 20 queries each, written by
   one member and **relevance-mapped independently** by another member (`eval/queries.jsonl`:
   query, repo, commit, relevant `path::qualname` list, query type). Query types:
   - "where is X implemented" (location),
   - behavioural ("which function retries failed requests"),
   - architecture / multi-step ("how does a request reach the database"),
   - **misleading** queries (wrong vocabulary, or asks for something that does not exist; correct
     answer is "not found"),
   - queries about **renamed** functions after a refresh.

### 8.2 Metrics
- **Recall@1, @5, @10** and **MRR@10** per system, per repo, per query type.
- **Query latency** p50/p95 (ms) on CPU; **indexing time**, **disk growth**, **peak memory**.
- **Citation validity** = share of cited `path:start-end` that exist and contain the named symbol
  (target 100% after validation; also report the pre-validation rate).
- **Explanation faithfulness:** on ≥ 30 explanations, two members label each claim as supported /
  unsupported by the cited lines; report the supported-claim rate and inter-rater agreement.
- **Abstention quality** on "does not exist" queries (correct "not found" rate).

### 8.3 Robustness tests
Index updates (edit/add/delete files), renamed functions, very large files (> 5k lines), files with
syntax errors, missing symbols, non-UTF-8 files, misleading queries.

### 8.4 Usability review
At least 3 people outside the team complete the journeys below with a think-aloud protocol. We log
difficulties in GitHub issues (label `usability`), reproduce critical defects, and ship at least one
improvement (or document a justified decision not to change).

**Reporting rule:** we report all failures and trade-offs, not only hand-picked successes.

## 9. End-to-end user journeys and success criteria

| # | Journey | Reproducible input | Expected outcome / success criteria |
|---|---------|--------------------|-------------------------------------|
| J1 | **Import and index** a repository | Local path of pinned eval repo #1 | Ingestion health shows files parsed / skipped / errors; indexing ≤ 2 min for ≤ 20k LOC on a laptop CPU; secrets files listed as excluded |
| J2 | **Exploratory query** | "Where is the input validation implemented?" on repo #1 | A mapped relevant function appears in top 5 (benchmark target: hybrid Recall@5 ≥ 0.70, and above BM25); results show `path:start-end`; p95 latency ≤ 1 s |
| J3 | **Navigate and explain** | Open top result, click a callee, request an explanation | Caller/callee links resolve to real symbols; explanation cites only existing line ranges (citation validity = 100%); shows a confidence level |
| J4 | **Refresh after a change** | Apply a scripted patch that renames `validate_input` → `check_payload` and edits 2 files, then refresh | Only changed files are re-parsed (logged); old name no longer returned; new name found; stale cached results invalidated |
| J5 | **Save an investigation and clean removal** | Pin 3 results, add a note, restart the app; then remove the project | Notebook (history, pins, notes) is restored after restart; after removal, no files for that project remain in the data directory |
| J6 | **Failure and recovery** | Import a folder containing a file with a syntax error, a 50 MB file and a `.env` file; then ask "where is the blockchain miner?" | Import completes; bad file reported as a parse error, large file skipped with a reason, `.env` excluded; the query returns "no confident match" instead of an invented function; the user can fix the file and refresh successfully |

All journeys are scripted in `tests/journeys/` with fixed inputs so they can be rerun for each release.

## 10. Compute and API-cost budget

- Embedding: CPU only. Rough estimate: a MiniLM-sized model encodes a few hundred functions per
  second on a laptop CPU; a 20k LOC repo (~1–2k symbols) indexes in well under a minute. Vectors are
  cached, so refreshes only encode changed symbols. (We will measure and report actual numbers.)
- LLM explanations: capped at **US $10 total** for the project. Estimated ~2k input + 300 output
  tokens per explanation; we log token counts per call and stop at the cap. A "no-LLM" mode shows
  retrieved code without explanation.
- No GPU training, LoRA or QLoRA planned.

## 11. Milestones

| Tag | Target date | Scope | Evidence |
|-----|-------------|-------|----------|
| — | Week 1 | Repo created, proposal, backlog, CI | This document, CI badge |
| **v0.1** feasibility & baseline | Week 3 | Safe parser, BM25 baseline, first embedding retriever, metrics, CodeSearchNet subset results, first 20 product queries | `eval/results_v0.1.md`, test run |
| **v0.2** integrated workflow | Week 6 | Workspace (import/refresh/remove), hybrid retrieval with filters, snippets + call graph navigation, incremental re-indexing, basic UI, J1–J4 pass | Demo script + journey tests |
| **v1.0** tested product | Week 9 | Explainer with validated citations, notebook + feedback, ≥ 60-query benchmark, robustness tests, usability review, final report | Evaluation report, release notes, demo video |

Each release has a short changelog (`CHANGELOG.md`) and a reproducible demo/test command.

## 12. Risks and mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| CodeSearchNet download/size issues | Delays v0.1 | Use HF Parquet mirror; start with a 10k-function sample; product benchmark does not depend on it |
| Embeddings slow on CPU | Poor indexing time | Small model, batching, caching by hash, index only symbols (not whole files) |
| LLM invents functions | Violates N1 | Constrained prompt, citation validator, abstain on low retrieval score, no-LLM mode |
| Benchmark leakage (same code in tuning and eval) | Inflated metrics | Split by repository, dedupe by normalised-code hash |
| Relevance labels biased | Unreliable metrics | Queries written and labelled by different members; disagreement log |
| Scope creep (UI polish) | Missed milestones | Prioritised backlog; must-haves first; Streamlit fallback UI |
| Team availability | Uneven work | Weekly PROGRESS.md, issues assigned to named members |

## 13. Team responsibilities

All three members must be able to explain the full system; ownership below means "leads and reviews".

| Member | Lead areas | Also reviews |
|--------|-----------|--------------|
| **Member A (Sai Ram Venkat Devineni)** | Ingestion: safe parser, exclude rules, symbol store, incremental re-indexing, call graph | Evaluation scripts |
| **Member B (Yashwanth Gummala, team lead)** | Retrieval: BM25, embeddings, hybrid fusion, filters, benchmark + metrics, CodeSearchNet prep | Explainer |
| **Member C (Nikhil Sai Prabhath Pinnaka)** | Product: UI/workspace, explainer + citation validator, notebook/feedback, usability study | Ingestion |

Every PR is reviewed by one other member; contributions are tracked in `PROGRESS.md` and the backlog.
