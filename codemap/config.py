"""Configuration: exclude rules and import limits.

Loaded from a TOML file (see config.example.toml). Never put secrets in it.
"""
from __future__ import annotations

import fnmatch
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_EXCLUDES = [
    ".git/*", "*/.git/*",
    ".venv/*", "*/.venv/*", "venv/*", "*/venv/*",
    "*/__pycache__/*", "__pycache__/*",
    "node_modules/*", "*/node_modules/*",
    ".env", "*/.env", ".env.*", "*/.env.*",
    "*.pem", "*.key", "id_rsa*", "*/id_rsa*",
    "*secret*", "*credential*",
]


@dataclass
class Config:
    exclude: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDES))
    max_file_bytes: int = 1_000_000      # skip single files larger than this
    max_files: int = 20_000              # refuse repos with more .py files
    data_dir: Path = Path(".codemap")    # where indexes are stored

    @classmethod
    def load(cls, path: str | Path | None) -> "Config":
        cfg = cls()
        if path is None:
            return cfg
        with open(path, "rb") as fh:
            raw = tomllib.load(fh)
        ingest = raw.get("ingest", {})
        cfg.exclude = list(DEFAULT_EXCLUDES) + list(ingest.get("extra_exclude", []))
        cfg.max_file_bytes = int(ingest.get("max_file_bytes", cfg.max_file_bytes))
        cfg.max_files = int(ingest.get("max_files", cfg.max_files))
        cfg.data_dir = Path(raw.get("storage", {}).get("data_dir", cfg.data_dir))
        return cfg

    def is_excluded(self, rel_path: str) -> bool:
        rel_path = rel_path.replace("\\", "/")
        name = rel_path.rsplit("/", 1)[-1]
        return any(
            fnmatch.fnmatch(rel_path, pat) or fnmatch.fnmatch(name, pat)
            for pat in self.exclude
        )
