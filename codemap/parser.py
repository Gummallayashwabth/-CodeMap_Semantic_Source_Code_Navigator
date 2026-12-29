"""Safe Python source parser.

Uses only ``ast.parse`` on file text. Imported code is NEVER imported, executed
or evaluated (requirement N2).
"""
from __future__ import annotations

import ast
import hashlib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .config import Config


@dataclass
class Symbol:
    id: str                 # "<path>::<qualname>"
    path: str               # repo-relative POSIX path
    qualname: str           # e.g. "Cart.add_item"
    name: str               # e.g. "add_item"
    kind: str               # "function" | "method" | "class"
    start_line: int
    end_line: int
    docstring: str
    signature: str
    calls: list[str] = field(default_factory=list)    # simple names called
    imports: list[str] = field(default_factory=list)  # module-level imports of the file
    file_sha256: str = ""
    source: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ParseReport:
    files_parsed: int = 0
    files_skipped: list[tuple[str, str]] = field(default_factory=list)  # (path, reason)
    parse_errors: list[tuple[str, str]] = field(default_factory=list)   # (path, message)

    def summary(self) -> str:
        return (f"parsed={self.files_parsed} skipped={len(self.files_skipped)} "
                f"errors={len(self.parse_errors)}")


def _call_name(node: ast.Call) -> str | None:
    fn = node.func
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        return fn.attr
    return None


def _module_imports(tree: ast.Module) -> list[str]:
    mods: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            mods.extend(f"{base}.{a.name}" if base else a.name for a in node.names)
    return mods


def _signature(node: ast.AST) -> str:
    if isinstance(node, ast.ClassDef):
        bases = ", ".join(ast.unparse(b) for b in node.bases)
        return f"class {node.name}({bases})" if bases else f"class {node.name}"
    assert isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    return f"{prefix} {node.name}({ast.unparse(node.args)})"


def parse_source(text: str, rel_path: str, file_sha256: str = "") -> list[Symbol]:
    """Parse Python source text into symbols. Raises SyntaxError on invalid code."""
    tree = ast.parse(text, filename=rel_path)
    lines = text.splitlines()
    imports = _module_imports(tree)
    symbols: list[Symbol] = []

    def visit(body: list[ast.stmt], prefix: str, in_class: bool) -> None:
        for node in body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            qual = f"{prefix}.{node.name}" if prefix else node.name
            if isinstance(node, ast.ClassDef):
                kind = "class"
            else:
                kind = "method" if in_class else "function"
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            end = node.end_lineno or node.lineno
            calls = sorted({n for c in ast.walk(node) if isinstance(c, ast.Call)
                            if (n := _call_name(c))})
            symbols.append(Symbol(
                id=f"{rel_path}::{qual}", path=rel_path, qualname=qual, name=node.name,
                kind=kind, start_line=start, end_line=end,
                docstring=ast.get_docstring(node) or "", signature=_signature(node),
                calls=calls, imports=imports, file_sha256=file_sha256,
                source="\n".join(lines[start - 1:end]),
            ))
            visit(node.body, qual, in_class=isinstance(node, ast.ClassDef))

    visit(tree.body, "", in_class=False)
    return symbols


def iter_python_files(root: Path):
    """Yield (abs_path, rel_path) for regular .py files under root (symlinks ignored)."""
    for path in sorted(root.rglob("*.py")):
        if path.is_symlink() or not path.is_file():
            continue
        yield path, path.relative_to(root).as_posix()


def parse_repository(root: str | Path, config: Config | None = None
                     ) -> tuple[list[Symbol], ParseReport]:
    config = config or Config()
    root = Path(root).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")
    report = ParseReport()
    symbols: list[Symbol] = []
    files = []
    for abs_path, rel in iter_python_files(root):
        if config.is_excluded(rel):
            report.files_skipped.append((rel, "excluded by config"))
        else:
            files.append((abs_path, rel))
    if len(files) > config.max_files:
        raise ValueError(f"Repository has {len(files)} Python files; limit is {config.max_files}")
    for abs_path, rel in files:
        size = abs_path.stat().st_size
        if size > config.max_file_bytes:
            report.files_skipped.append((rel, f"too large ({size} bytes)"))
            continue
        raw = abs_path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            report.parse_errors.append((rel, "not valid UTF-8"))
            continue
        try:
            symbols.extend(parse_source(text, rel, digest))
        except SyntaxError as exc:
            report.parse_errors.append((rel, f"SyntaxError line {exc.lineno}: {exc.msg}"))
            continue
        report.files_parsed += 1
    return symbols, report
