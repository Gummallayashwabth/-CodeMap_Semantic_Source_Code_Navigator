"""Run a retrieval benchmark from a JSONL query file.

Each line: {"id": "q001", "repo": "sample", "query": "...", "relevant": ["path::qualname", ...],
            "type": "location"}
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .config import Config
from .metrics import hit_at_k, mean, reciprocal_rank
from .parser import parse_repository
from .retrieval import BM25Retriever


def evaluate(retriever, queries: list[dict], ks=(1, 5, 10)) -> dict:
    rows = []
    for q in queries:
        t0 = time.perf_counter()
        ranked = [r.symbol.id for r in retriever.search(q["query"], k=max(ks))]
        ms = (time.perf_counter() - t0) * 1000
        rel = set(q["relevant"])
        rows.append({"id": q["id"], "rr": reciprocal_rank(ranked, rel, 10), "ms": ms,
                     **{f"hit@{k}": hit_at_k(ranked, rel, k) for k in ks}})
    lat = sorted(r["ms"] for r in rows)
    return {
        "retriever": retriever.name, "n_queries": len(rows),
        "MRR@10": round(mean([r["rr"] for r in rows]), 4),
        **{f"Recall@{k}": round(mean([r[f'hit@{k}'] for r in rows]), 4) for k in ks},
        "latency_p50_ms": round(lat[len(lat) // 2], 2) if lat else None,
        "latency_p95_ms": round(lat[min(len(lat) - 1, int(0.95 * len(lat)))], 2) if lat else None,
        "per_query": rows,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="codemap-eval")
    ap.add_argument("repo")
    ap.add_argument("queries")
    args = ap.parse_args(argv)
    symbols, _ = parse_repository(args.repo, Config())
    queries = [json.loads(l) for l in Path(args.queries).read_text().splitlines() if l.strip()]
    res = evaluate(BM25Retriever(symbols), queries)
    res.pop("per_query")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
