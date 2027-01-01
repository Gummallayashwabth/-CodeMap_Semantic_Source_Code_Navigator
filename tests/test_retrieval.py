import json
from pathlib import Path

import pytest

from codemap.evaluate import evaluate
from codemap.parser import parse_repository
from codemap.retrieval import BM25Retriever, Filters, HybridRetriever
from codemap.tokens import tokenize

HERE = Path(__file__).parent
SAMPLE = HERE / "fixtures" / "sample_repo"


@pytest.fixture(scope="module")
def bm25():
    symbols, _ = parse_repository(SAMPLE)
    return BM25Retriever(symbols)


def test_tokenize_splits_identifiers():
    assert tokenize("createConnection db_path HTTPServer") == ["create", "connection", "db", "path", "http", "server"]


def test_bm25_finds_db_connection(bm25):
    top = bm25.search("which function creates the database connection", k=3)
    assert top[0].symbol.id == "shop/db.py::create_connection"
    assert top[0].citation == "shop/db.py:4-7"


def test_filters(bm25):
    res = bm25.search("cart", k=10, filters=Filters(kind="class"))
    assert res and all(r.symbol.kind == "class" for r in res)
    res = bm25.search("order", k=10, filters=Filters(path_glob="shop/db.py"))
    assert all(r.symbol.path == "shop/db.py" for r in res)


def test_empty_query_rejected(bm25):
    with pytest.raises(ValueError):
        bm25.search("   ")


def test_no_match_returns_empty(bm25):
    assert bm25.search("blockchain miner") == []


def test_hybrid_fusion_runs(bm25):
    hybrid = HybridRetriever([bm25, bm25])
    res = hybrid.search("input validation", k=2)
    assert res[0].symbol.id == "shop/validation.py::validate_input"


def test_evaluate_example_queries(bm25):
    qs = [json.loads(l) for l in (HERE.parent / "eval" / "queries.example.jsonl").read_text().splitlines()]
    res = evaluate(bm25, qs)
    assert res["n_queries"] == 4
    assert 0.0 <= res["MRR@10"] <= 1.0
