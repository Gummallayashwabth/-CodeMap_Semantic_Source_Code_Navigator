import pytest

from codemap.metrics import hit_at_k, recall_at_k, reciprocal_rank
from codemap.parser import parse_source
from codemap.store import load_symbols, remove_project, save_symbols


def test_metrics():
    ranked = ["a", "b", "c"]
    assert reciprocal_rank(ranked, {"b"}) == 0.5
    assert reciprocal_rank(ranked, {"z"}) == 0.0
    assert hit_at_k(ranked, {"c"}, 2) == 0.0
    assert recall_at_k(ranked, {"a", "c", "z"}, 3) == pytest.approx(2 / 3)


def test_store_roundtrip_and_clean_removal(tmp_path):
    syms = parse_source("def f():\n    return 1\n", "m.py")
    save_symbols(tmp_path, "demo", syms, {"n": 1})
    assert load_symbols(tmp_path, "demo")[0].id == "m.py::f"
    assert remove_project(tmp_path, "demo")
    assert list(tmp_path.iterdir()) == []


def test_project_name_validated(tmp_path):
    with pytest.raises(ValueError):
        save_symbols(tmp_path, "../escape", [], {})
