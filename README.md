# CodeMap: Semantic Source-Code Navigator

Ask questions about an unfamiliar Python repository in plain English and get the real functions that
answer them, with exact `file:line` references.

DSC 120A, Generative AI Projects

## Status

🚧 Work in progress. Code is being added to this repository in stages, so the features below
describe the goal and may not be here yet.

## Problem

Developers who join a team or inherit a codebase spend a lot of time finding where things happen:
"Where is input validation implemented?", "Which function opens the database connection?"

- **Keyword search** (`grep`) matches exact words only, so searching for "authenticate" misses a
  function named `check_credentials`.
- **Chat assistants** understand the question but can invent functions or file paths that do not exist.

CodeMap aims to combine plain-English questions with answers that always point to real code.

## Planned features

- **Safe parsing:** read Python code with the `ast` module, without ever running it
- **Safe import:** skip secrets, virtual environments and oversized files
- **Search:** keyword (BM25), embedding, and hybrid search that combines both rankings
- **Exact references:** every result shows its file path and line range
- **Filters:** by function, class or method, by path, and by package
- **Navigation:** follow callers and callees
- **Incremental re-indexing:** process only the files that changed
- **Grounded explanations:** a language model explains retrieved code, and every citation is checked

Out of scope: languages other than Python, writing or editing code, and running user code.

## Architecture (planned)

```mermaid
flowchart LR
    A[Python repo] --> B[Safe file walker] --> C[AST parser] --> D[(Symbol store)]
    D --> E[BM25 index]
    D --> F[Embedding index]
    Q[Question + filters] --> R{Retriever}
    E --> R
    F --> R
    R --> H[Hybrid ranking] --> O[Results with file:line]
    O --> X[Explainer with checked citations]
```

## Roadmap

| Version | Goal | Main work |
|---------|------|-----------|
| v0.1 | Baseline | Safe parser, BM25 search, first embedding search, first benchmark results |
| v0.2 | Integrated product | Basic web UI, hybrid search with filters, caller/callee links, incremental re-indexing |
| v1.0 | Tested product | Grounded explanations, saved investigations, 60+ question benchmark, usability review |

## Data

We plan to evaluate on the Python subset of [CodeSearchNet](https://github.com/github/CodeSearchNet)
and on at least 3 permissively licensed repositories that were not used for tuning. Datasets, user
code and API keys are never committed to this repository.

## Team

| Member | Lead area |
|--------|-----------|
| Yashwanth Gummala (team lead) | Retrieval and evaluation |
| Sai Ram Venkat Devineni | Ingestion, parser, incremental indexing |
| Nikhil Sai Prabhath Pinnaka | Product UI, explainer, usability |
