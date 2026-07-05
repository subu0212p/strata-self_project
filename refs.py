"""
refs.py — branches and HEAD: human-friendly names pointing at commit hashes.

Read OVERVIEW.md, Milestone 6, before this file.

A commit hash like `a3f9c1e...` is how Strata identifies a commit
internally, but nobody wants to type that to switch branches. A "ref" is
just a small text file whose entire content is a commit hash - `main` is
a ref, `feature-x` is a ref. HEAD is special: it usually doesn't hold a
hash directly, but instead a *pointer to a ref* ("I am currently on
branch main"), so that when you make a new commit, Strata knows which
branch's pointer to move forward.
"""

import os

from objects import repo_path


def current_branch() -> str | None:
    """Returns the branch name HEAD points to, or None if HEAD points
    directly at a commit hash instead (a 'detached HEAD' state)."""
    with open(repo_path("HEAD")) as f:
        content = f.read().strip()
    if content.startswith("ref: refs/heads/"):
        return content[len("ref: refs/heads/"):]
    return None


def get_head_commit() -> str | None:
    """Resolve HEAD all the way down to an actual commit hash."""
    branch = current_branch()
    if branch is not None:
        return get_branch_commit(branch)
    with open(repo_path("HEAD")) as f:
        content = f.read().strip()
    return content or None


def get_branch_commit(branch: str) -> str | None:
    path = repo_path("refs", "heads", branch)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return f.read().strip() or None


def set_branch_commit(branch: str, commit_hash: str) -> None:
    path = repo_path("refs", "heads", branch)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(commit_hash + "\n")


def create_branch(branch: str, commit_hash: str) -> None:
    if get_branch_commit(branch) is not None:
        raise ValueError(f"branch '{branch}' already exists")
    set_branch_commit(branch, commit_hash)


def set_head_to_branch(branch: str) -> None:
    with open(repo_path("HEAD"), "w") as f:
        f.write(f"ref: refs/heads/{branch}\n")


def set_head_detached(commit_hash: str) -> None:
    with open(repo_path("HEAD"), "w") as f:
        f.write(commit_hash + "\n")


def list_branches() -> list[str]:
    heads_dir = repo_path("refs", "heads")
    if not os.path.exists(heads_dir):
        return []
    return sorted(os.listdir(heads_dir))
