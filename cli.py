"""Command-line interface (v0.1). A web UI replaces this as the main product in v0.2.

Usage:
    codemap index <repo_path> --project NAME
    codemap search "natural language query" --project NAME [--kind function] [-k 5]
    codemap remove --project NAME
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .config import Config
from .parser import parse_repository
from .retrieval import BM25Retriever, Filters
from .store import load_symbols, remove_project, save_symbols


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="codemap")
    ap.add_argument("--config", default=None, help="Path to a TOML config (see config.example.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_index = sub.add_parser("index", help="Parse and index a Python repository")
    p_index.add_argument("repo")
    p_index.add_argument("--project", required=True)

    p_search = sub.add_parser("search", help="Search an indexed project")
    p_search.add_argument("query")
    p_search.add_argument("--project", required=True)
    p_search.add_argument("-k", type=int, default=5)
    p_search.add_argument("--kind", choices=["function", "method", "class"])
    p_search.add_argument("--path", dest="path_glob")

    p_rm = sub.add_parser("remove", help="Delete a project's index")
    p_rm.add_argument("--project", required=True)

    args = ap.parse_args(argv)
    cfg = Config.load(args.config)
    try:
        if args.cmd == "index":
            t0 = time.perf_counter()
            symbols, report = parse_repository(args.repo, cfg)
            secs = time.perf_counter() - t0
            save_symbols(cfg.data_dir, args.project, symbols, {
                "repo": str(Path(args.repo).resolve()), "n_symbols": len(symbols),
                "report": report.summary(), "index_seconds": round(secs, 3),
            })
            print(f"Indexed {len(symbols)} symbols in {secs:.2f}s ({report.summary()})")
            for path, reason in report.files_skipped:
                print(f"  skipped {path}: {reason}")
            for path, msg in report.parse_errors:
                print(f"  error   {path}: {msg}")
        elif args.cmd == "search":
            symbols = load_symbols(cfg.data_dir, args.project)
            retriever = BM25Retriever(symbols)
            t0 = time.perf_counter()
            results = retriever.search(args.query, k=args.k,
                                       filters=Filters(kind=args.kind, path_glob=args.path_glob))
            ms = (time.perf_counter() - t0) * 1000
            if not results:
                print("No matching code found. Try different words, or check the project is indexed.")
            for r in results:
                doc = r.symbol.docstring.splitlines()[0] if r.symbol.docstring else ""
                print(f"{r.rank:>2}. {r.symbol.qualname} [{r.symbol.kind}] {r.citation} "
                      f"score={r.score:.2f}\n    {doc}")
            print(f"({retriever.name}, {ms:.1f} ms)")
        elif args.cmd == "remove":
            print("Removed." if remove_project(cfg.data_dir, args.project) else "No such project.")
    except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
