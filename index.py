"""
index.py — the staging area (Strata's equivalent of Git's "index" / "cache").

Read OVERVIEW.md, Milestone 2, before this file.

The index is the answer to "what would go into my NEXT commit if I ran
`commit` right now?" Running `add <file>` doesn't commit anything - it just
records "this file's current content is staged" in the index. `commit`
later reads the index to decide what to snapshot.

We store the index as a simple JSON file mapping path -> blob hash. Real
Git uses a custom binary format for speed at huge scale; JSON is the right
trade-off for a learning project (you can `cat .strata/index` and read it).
"""

import json
import os

from objects import repo_path

INDEX_FILE = "index"


def read_index() -> dict:
    path = repo_path(INDEX_FILE)
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def write_index(index: dict) -> None:
    with open(repo_path(INDEX_FILE), "w") as f:
        json.dump(index, f, indent=2, sort_keys=True)


def stage_file(path: str, blob_hash: str) -> None:
    index = read_index()
    index[path.replace(os.sep, "/")] = blob_hash
    write_index(index)


def unstage_file(path: str) -> None:
    index = read_index()
    index.pop(path.replace(os.sep, "/"), None)
    write_index(index)
