"""Download the CodeSearchNet Python subset and build a repository-split benchmark.

Requires: pip install -e .[data]
Output (git-ignored): data/csn_python/{corpus,queries}_{split}.jsonl

- Uses the Hugging Face mirror "code-search-net/code_search_net" (config "python").
- Docstrings are used as queries; they are REMOVED from the indexed code to avoid trivial matches.
- Splits are the official ones, which are already separated by repository.
- Near-duplicate functions (same normalised code hash) are dropped from test if they appear in train.

Raw data is NOT committed to GitHub (each function keeps its own upstream license).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from pathlib import Path


def normalise(code: str) -> str:
    return re.sub(r"\s+", " ", code).strip()


def strip_docstring(code: str) -> str:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    fn = tree.body[0] if tree.body else None
    if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(fn):
        fn.body = fn.body[1:] or [ast.Pass()]
        return ast.unparse(tree)
    return code


def main() -> None:
    from datasets import load_dataset

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/csn_python")
    ap.add_argument("--max-per-split", type=int, default=10000)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    train_hashes: set[str] = set()
    for split in ["train", "validation", "test"]:
        ds = load_dataset("code-search-net/code_search_net", "python", split=split)
        ds = ds.select(range(min(args.max_per_split, len(ds))))
        n_dup = 0
        with open(out / f"corpus_{split}.jsonl", "w") as fc, open(out / f"queries_{split}.jsonl", "w") as fq:
            for i, row in enumerate(ds):
                code = strip_docstring(row["whole_func_string"])
                h = hashlib.sha1(normalise(code).encode()).hexdigest()
                if split == "train":
                    train_hashes.add(h)
                elif h in train_hashes:
                    n_dup += 1
                    continue
                doc_id = f"{row['repository_name']}/{row['func_path_in_repository']}::{row['func_name']}"
                fc.write(json.dumps({"id": doc_id, "repo": row["repository_name"], "code": code,
                                     "url": row["func_code_url"]}) + "\n")
                query = row["func_documentation_string"].strip().split("\n\n")[0]
                fq.write(json.dumps({"id": f"{split}-{i}", "query": query, "relevant": [doc_id]}) + "\n")
        print(f"{split}: wrote {len(ds) - n_dup} rows, dropped {n_dup} duplicates of train")


if __name__ == "__main__":
    main()
