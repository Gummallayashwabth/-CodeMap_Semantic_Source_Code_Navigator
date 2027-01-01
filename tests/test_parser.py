from pathlib import Path

from codemap.config import Config
from codemap.parser import parse_repository, parse_source

SAMPLE = Path(__file__).parent / "fixtures" / "sample_repo"


def test_parses_functions_classes_methods_with_lines():
    symbols, report = parse_repository(SAMPLE)
    by_id = {s.id: s for s in symbols}
    conn = by_id["shop/db.py::create_connection"]
    assert conn.kind == "function"
    assert (conn.start_line, conn.end_line) == (4, 7)
    assert conn.docstring.startswith("Open a new SQLite")
    assert len(conn.file_sha256) == 64
    assert by_id["shop/cart.py::Cart"].kind == "class"
    add = by_id["shop/cart.py::Cart.add_item"]
    assert add.kind == "method"
    assert "validate_input" in add.calls
    assert ".validation.validate_input" in add.imports


def test_never_executes_code(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    symbols, _ = parse_repository(SAMPLE)  # would raise SystemExit if executed
    assert any(s.id == "shop/dangerous.py::harmless" for s in symbols)
    assert not (tmp_path / "CODEMAP_EXECUTED_ME.txt").exists()


def test_syntax_error_is_reported_not_fatal():
    _, report = parse_repository(SAMPLE)
    assert any(p == "shop/broken.py" for p, _ in report.parse_errors)
    assert report.files_parsed >= 4


def test_secret_files_are_excluded():
    symbols, report = parse_repository(SAMPLE)
    assert ("shop/secrets_config.py", "excluded by config") in report.files_skipped
    assert not any(s.path == "shop/secrets_config.py" for s in symbols)


def test_large_files_skipped(tmp_path):
    (tmp_path / "big.py").write_text("x = 1\n" * 1000)
    cfg = Config(max_file_bytes=100)
    symbols, report = parse_repository(tmp_path, cfg)
    assert symbols == []
    assert report.files_skipped[0][0] == "big.py"


def test_decorated_function_starts_at_decorator():
    src = "import functools\n\n@functools.cache\ndef f(x):\n    return x\n"
    (sym,) = parse_source(src, "m.py")
    assert sym.start_line == 3 and sym.end_line == 5
