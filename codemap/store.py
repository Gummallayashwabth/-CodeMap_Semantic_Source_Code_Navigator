"""Persist parsed symbols per project (JSON for v0.1; SQLite planned for v0.2)."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from .parser import Symbol

_SAFE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def _project_dir(data_dir: Path, project: str) -> Path:
    if not _SAFE.match(project):
        raise ValueError("Project name must be 1-64 chars of letters, digits, '.', '_' or '-'.")
    return Path(data_dir) / project


def save_symbols(data_dir: Path, project: str, symbols: list[Symbol], meta: dict) -> Path:
    d = _project_dir(data_dir, project)
    d.mkdir(parents=True, exist_ok=True)
    (d / "symbols.json").write_text(json.dumps([s.to_dict() for s in symbols]))
    (d / "meta.json").write_text(json.dumps(meta, indent=2))
    return d


def load_symbols(data_dir: Path, project: str) -> list[Symbol]:
    f = _project_dir(data_dir, project) / "symbols.json"
    if not f.exists():
        raise FileNotFoundError(f"Project '{project}' is not indexed. Run: codemap index <path> --project {project}")
    return [Symbol(**d) for d in json.loads(f.read_text())]


def remove_project(data_dir: Path, project: str) -> bool:
    d = _project_dir(data_dir, project)
    if d.exists():
        shutil.rmtree(d)
        return True
    return False
