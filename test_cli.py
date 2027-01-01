from pathlib import Path

from codemap.cli import main

SAMPLE = Path(__file__).parent / "fixtures" / "sample_repo"


def test_cli_index_search_remove(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # data dir .codemap is created here
    assert main(["index", str(SAMPLE), "--project", "sample"]) == 0
    assert main(["search", "database connection", "--project", "sample", "-k", "1"]) == 0
    out = capsys.readouterr().out
    assert "create_connection" in out and "shop/db.py:4-7" in out
    assert main(["remove", "--project", "sample"]) == 0
    assert main(["search", "x", "--project", "sample"]) == 2
