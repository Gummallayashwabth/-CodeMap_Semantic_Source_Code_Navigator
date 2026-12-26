"""Tokenisation for code-aware keyword search."""
from __future__ import annotations

import re

_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")
STOPWORDS = {
    "the", "a", "an", "is", "are", "of", "to", "in", "for", "and", "or", "on", "with",
    "where", "which", "what", "how", "does", "do", "that", "this", "it", "be", "by",
    "from", "self", "def", "return", "none", "true", "false", "function", "implemented",
}


def split_identifier(token: str) -> list[str]:
    parts: list[str] = []
    for chunk in token.split("_"):
        parts.extend(p for p in _CAMEL.split(chunk) if p)
    return parts


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for word in _WORD.findall(text):
        for part in split_identifier(word):
            low = part.lower()
            if len(low) > 1 and low not in STOPWORDS:
                out.append(low)
    return out
