"""Common ranking interface for lexical, semantic and hybrid retrieval."""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from typing import Protocol

from .bm25 import BM25
from .parser import Symbol
from .tokens import tokenize


@dataclass
class Filters:
    kind: str | None = None          # "function" | "method" | "class"
    path_glob: str | None = None     # e.g. "shop/*.py"
    package: str | None = None       # e.g. "shop" (path prefix)

    def accepts(self, s: Symbol) -> bool:
        if self.kind and s.kind != self.kind:
            return False
        if self.path_glob and not fnmatch.fnmatch(s.path, self.path_glob):
            return False
        if self.package and not (s.path == self.package or s.path.startswith(self.package.rstrip("/") + "/")):
            return False
        return True


@dataclass
class Result:
    symbol: Symbol
    score: float
    rank: int

    @property
    def citation(self) -> str:
        s = self.symbol
        return f"{s.path}:{s.start_line}-{s.end_line}"


class Retriever(Protocol):
    name: str

    def search(self, query: str, k: int = 10, filters: Filters | None = None) -> list[Result]: ...


def symbol_text(s: Symbol) -> str:
    """Text representation of a symbol used for indexing."""
    path_words = s.path.replace("/", " ").replace(".py", "")
    return " ".join([s.qualname, s.signature, s.docstring, path_words, " ".join(s.calls)])


def validate_query(query: str, max_len: int = 500) -> str:
    q = (query or "").strip()
    if not q:
        raise ValueError("Query is empty.")
    if len(q) > max_len:
        raise ValueError(f"Query is longer than {max_len} characters.")
    return q


class BM25Retriever:
    """Keyword baseline (B0)."""

    name = "bm25"

    def __init__(self, symbols: list[Symbol]):
        self.symbols = symbols
        self.index = BM25([tokenize(symbol_text(s)) for s in symbols])

    def search(self, query: str, k: int = 10, filters: Filters | None = None) -> list[Result]:
        q = validate_query(query)
        scored = self.index.scores(tokenize(q))
        ranked = sorted(scored.items(), key=lambda kv: (-kv[1], self.symbols[kv[0]].id))
        out: list[Result] = []
        for i, score in ranked:
            s = self.symbols[i]
            if filters and not filters.accepts(s):
                continue
            out.append(Result(s, score, len(out) + 1))
            if len(out) == k:
                break
        return out


class EmbeddingRetriever:
    """Semantic retrieval (S1) with a pretrained sentence-transformers model on CPU.

    Requires the optional dependency: ``pip install -e .[embed]``.
    Vectors should be cached by ``file_sha256`` (TODO for v0.1: on-disk cache).
    """

    name = "embedding"

    def __init__(self, symbols: list[Symbol],
                 model_name: str = "sentence-transformers/all-MiniLM-L6-v2", batch_size: int = 64):
        from sentence_transformers import SentenceTransformer  # optional dependency
        import numpy as np

        self._np = np
        self.symbols = symbols
        self.model = SentenceTransformer(model_name, device="cpu")
        texts = [symbol_text(s) + "\n" + s.source[:2000] for s in symbols]
        self.vectors = self.model.encode(texts, batch_size=batch_size,
                                         normalize_embeddings=True, show_progress_bar=False)

    def search(self, query: str, k: int = 10, filters: Filters | None = None) -> list[Result]:
        q = validate_query(query)
        qv = self.model.encode([q], normalize_embeddings=True)[0]
        sims = self.vectors @ qv
        out: list[Result] = []
        for i in self._np.argsort(-sims):
            s = self.symbols[int(i)]
            if filters and not filters.accepts(s):
                continue
            out.append(Result(s, float(sims[i]), len(out) + 1))
            if len(out) == k:
                break
        return out


class HybridRetriever:
    """Reciprocal Rank Fusion of several retrievers (S2)."""

    name = "hybrid"

    def __init__(self, retrievers: list[Retriever], rrf_k: int = 60, depth: int = 50):
        self.retrievers, self.rrf_k, self.depth = retrievers, rrf_k, depth

    def search(self, query: str, k: int = 10, filters: Filters | None = None) -> list[Result]:
        fused: dict[str, float] = {}
        by_id: dict[str, Symbol] = {}
        for r in self.retrievers:
            for res in r.search(query, k=self.depth, filters=filters):
                fused[res.symbol.id] = fused.get(res.symbol.id, 0.0) + 1.0 / (self.rrf_k + res.rank)
                by_id[res.symbol.id] = res.symbol
        ranked = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        return [Result(by_id[sid], score, i + 1) for i, (sid, score) in enumerate(ranked)]
