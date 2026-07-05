"""
commits.py — commit objects and the commit history graph.

Read OVERVIEW.md, Milestones 4-5, before this file.

A commit object stores: which tree it snapshots, who its parent commit is,
and a message. The parent pointer is what turns a pile of independent
snapshots into a *history* - by following parent -> parent -> parent, you
can walk backwards through everything that ever happened, which is
exactly what `log` (and merge-base-finding) does.
"""

import time

from objects import hash_object, read_object


def create_commit(tree_hash: str, parent_hash: str | None, message: str, author: str) -> str:
    lines = [f"tree {tree_hash}"]
    if parent_hash:
        lines.append(f"parent {parent_hash}")
    timestamp = int(time.time())
    lines.append(f"author {author} {timestamp}")
    lines.append("")
    lines.append(message)
    data = "\n".join(lines).encode()
    return hash_object(data, "commit")


def read_commit(commit_hash: str) -> dict:
    obj_type, data = read_object(commit_hash)
    if obj_type != "commit":
        raise ValueError(f"{commit_hash} is not a commit (it's a {obj_type})")

    text = data.decode()
    header, _, message = text.partition("\n\n")
    result = {"tree": None, "parent": None, "author": None, "message": message}
    for line in header.splitlines():
        key, _, value = line.partition(" ")
        if key == "tree":
            result["tree"] = value
        elif key == "parent":
            result["parent"] = value
        elif key == "author":
            result["author"] = value
    return result


def walk_history(commit_hash: str):
    """Yield (hash, commit_dict) walking backwards from commit_hash to the
    very first commit, following parent pointers."""
    current = commit_hash
    while current:
        commit = read_commit(current)
        yield current, commit
        current = commit["parent"]


def find_merge_base(commit_a: str, commit_b: str) -> str | None:
    """Find the most recent commit that is an ancestor of both branches -
    the common reference point a three-way merge needs. Simple approach:
    collect every ancestor of A, then walk B's ancestors (newest to oldest)
    until we hit one that's in A's set - the first match found this way is
    guaranteed to be the *most recent* shared ancestor."""
    ancestors_a = {h for h, _ in walk_history(commit_a)}
    for h, _ in walk_history(commit_b):
        if h in ancestors_a:
            return h
    return None
