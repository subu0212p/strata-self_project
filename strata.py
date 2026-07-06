#!/usr/bin/env python3
"""
Strata — a simplified Git-like version control system built from scratch.

Read OVERVIEW.md first. This is the command-line entrypoint; each command
delegates to objects.py / index.py / refs.py / trees.py / commits.py /
diff.py / merge.py, which is where the actual logic (and its explanation)
lives.

Usage: python3 strata.py <command> [args]
"""

import os
import sys

import objects
import index as index_mod
import refs
import trees
import commits
import diff as diff_mod
import merge as merge_mod

AUTHOR = os.environ.get("STRATA_AUTHOR", "Strata User <you@example.com>")


def _require_repo():
    if not os.path.exists(objects.STRATA_DIR):
        print("fatal: not a strata repository (run `strata init` first)")
        sys.exit(1)


def cmd_init(args):
    objects.init_repo()
    print(f"Initialized empty Strata repository in {os.path.abspath(objects.STRATA_DIR)}")


def cmd_hash_object(args):
    _require_repo()
    path = args[0]
    with open(path, "rb") as f:
        data = f.read()
    sha1 = objects.hash_object(data, "blob")
    print(sha1)


def cmd_cat_file(args):
    _require_repo()
    sha1 = args[0]
    _, data = objects.read_object(sha1)
    sys.stdout.write(data.decode(errors="replace"))


_EXCLUDED_DIRS = {"__pycache__"}


def _walk_working_files():
    """Every real file in the working directory, excluding Strata's own
    .strata folder, our outer .git (for when this project is itself
    checked into git for deployment), and __pycache__ (Python's own
    compiled-bytecode cache directory - not source, not something anyone
    would ever want version-controlled, and binary content that would
    crash a text-based diff if it were ever treated as a trackable file)."""
    result = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [
            d for d in dirs
            if d != objects.STRATA_DIR and not d.startswith(".git") and d not in _EXCLUDED_DIRS
        ]
        for name in files:
            path = os.path.relpath(os.path.join(root, name), ".").replace(os.sep, "/")
            result.append(path)
    return sorted(result)


def cmd_add(args):
    _require_repo()
    paths = args
    if paths == ["."]:
        paths = _walk_working_files()
    for path in paths:
        with open(path, "rb") as f:
            data = f.read()
        blob_hash = objects.hash_object(data, "blob")
        index_mod.stage_file(path, blob_hash)
        print(f"staged {path} ({blob_hash[:8]})")


def cmd_status(args):
    _require_repo()
    idx = index_mod.read_index()
    head_commit = refs.get_head_commit()
    committed_files = {}
    if head_commit:
        tree_hash = commits.read_commit(head_commit)["tree"]
        committed_files = trees.read_tree_flat(tree_hash)

    working_files = set(_walk_working_files())
    staged_paths = set(idx.keys())
    committed_paths = set(committed_files.keys())

    branch = refs.current_branch() or "(detached HEAD)"
    print(f"On branch {branch}")

    to_be_committed = [p for p in staged_paths if idx[p] != committed_files.get(p)]
    if to_be_committed:
        print("Changes to be committed:")
        for p in sorted(to_be_committed):
            print(f"  staged: {p}")

    not_staged = []
    for path in working_files & (staged_paths | committed_paths):
        with open(path, "rb") as f:
            current_hash = objects.hash_object(f.read(), "blob", write=False)
        staged_hash = idx.get(path, committed_files.get(path))
        if current_hash != staged_hash:
            not_staged.append(path)
    if not_staged:
        print("Changes not staged for commit:")
        for p in sorted(not_staged):
            print(f"  modified: {p}")

    untracked = working_files - staged_paths - committed_paths
    if untracked:
        print("Untracked files:")
        for p in sorted(untracked):
            print(f"  {p}")

    if not (to_be_committed or not_staged or untracked):
        print("nothing to commit, working tree clean")


def cmd_commit(args):
    _require_repo()
    if "-m" not in args:
        print('usage: strata commit -m "message"')
        sys.exit(1)
    message = args[args.index("-m") + 1]

    idx = index_mod.read_index()
    if not idx:
        print("nothing staged - use `strata add <file>` first")
        sys.exit(1)

    tree_hash = trees.build_tree_from_index(idx)
    parent_hash = refs.get_head_commit()

    if parent_hash:
        parent_tree = commits.read_commit(parent_hash)["tree"]
        if parent_tree == tree_hash:
            print("nothing to commit - tree is identical to HEAD")
            return

    commit_hash = commits.create_commit(tree_hash, parent_hash, message, AUTHOR)

    branch = refs.current_branch()
    if branch:
        refs.set_branch_commit(branch, commit_hash)
    else:
        refs.set_head_detached(commit_hash)

    print(f"[{branch or 'detached'} {commit_hash[:8]}] {message}")


def cmd_log(args):
    _require_repo()
    head = refs.get_head_commit()
    if not head:
        print("no commits yet")
        return
    for h, commit in commits.walk_history(head):
        print(f"commit {h}")
        print(f"Author: {commit['author']}")
        print(f"\n    {commit['message']}\n")


def cmd_branch(args):
    _require_repo()
    if not args:
        current = refs.current_branch()
        for b in refs.list_branches():
            marker = "*" if b == current else " "
            print(f"{marker} {b}")
        return
    name = args[0]
    head = refs.get_head_commit()
    if head is None:
        print("cannot create a branch - no commits yet")
        sys.exit(1)
    refs.create_branch(name, head)
    print(f"Created branch '{name}'")


def _restore_working_files(tree_files: dict):
    for path, blob_hash in tree_files.items():
        parent_dir = os.path.dirname(path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        _, data = objects.read_object(blob_hash)
        with open(path, "wb") as f:
            f.write(data)


def cmd_checkout(args):
    _require_repo()
    target = args[0]

    branch_commit = refs.get_branch_commit(target)
    if branch_commit is not None:
        commit_hash = branch_commit
        refs.set_head_to_branch(target)
    else:
        commit_hash = target
        refs.set_head_detached(commit_hash)

    tree_hash = commits.read_commit(commit_hash)["tree"]
    tree_files = trees.read_tree_flat(tree_hash)
    _restore_working_files(tree_files)
    index_mod.write_index(dict(tree_files))
    print(f"Switched to '{target}'")


def cmd_diff(args):
    """Compares the CURRENT WORKING DIRECTORY against the last commit -
    not staged-vs-committed. This is a deliberate choice: `strata add`ing a
    file before you can see a diff of it would be a surprising, annoying
    requirement for a beginner tool, and `status` already reports the
    staged/unstaged/untracked split separately for anyone who needs that
    distinction. (Real Git actually splits this into two commands - plain
    `git diff` is working-tree-vs-index, and `git diff --cached` is
    index-vs-HEAD - see CONCEPTS_QA.md for why we collapsed that into one
    command here.)"""
    _require_repo()
    head_commit = refs.get_head_commit()
    committed_files = {}
    if head_commit:
        tree_hash = commits.read_commit(head_commit)["tree"]
        committed_files = trees.read_tree_flat(tree_hash)

    working_files = set(_walk_working_files())
    paths = args if args else sorted(working_files | set(committed_files))
    for path in paths:
        old_hash = committed_files.get(path)
        working_bytes = None
        if path in working_files:
            with open(path, "rb") as f:
                working_bytes = f.read()
            new_hash = objects.hash_object(working_bytes, "blob", write=False)
        else:
            new_hash = None  # file was committed before but no longer exists on disk
        if old_hash == new_hash:
            continue

        print(f"--- a/{path}")
        print(f"+++ b/{path}")
        # Read everything as bytes and only decode for display - a binary
        # file (an image, a compiled binary, anything non-text) has no
        # meaningful *line* diff, and trying to force one by decoding as
        # UTF-8 would crash the whole command on the first non-text byte
        # it hits. Real `git diff` handles this the same way: it detects
        # binary content and prints "Binary files differ" instead of
        # attempting a line-by-line diff.
        try:
            old_lines = (
                objects.read_object(old_hash)[1].decode("utf-8").splitlines() if old_hash else []
            )
            new_lines = working_bytes.decode("utf-8").splitlines() if working_bytes is not None else []
        except UnicodeDecodeError:
            print(f"Binary files a/{path} and b/{path} differ")
            continue
        print(diff_mod.format_diff(old_lines, new_lines))


def cmd_merge(args):
    _require_repo()
    their_branch = args[0]
    our_commit = refs.get_head_commit()
    their_commit = refs.get_branch_commit(their_branch)
    if their_commit is None:
        print(f"fatal: branch '{their_branch}' not found")
        sys.exit(1)

    merged_files, conflicts = merge_mod.three_way_merge(our_commit, their_commit)

    _restore_working_files(merged_files)
    index_mod.write_index(merged_files)

    if conflicts:
        print("Automatic merge failed for these files (resolve manually, then `add` + `commit`):")
        for path in conflicts:
            print(f"  CONFLICT: {path}")
        return

    tree_hash = trees.build_tree_from_index(merged_files)
    branch = refs.current_branch()

    # A real Git merge commit has two parents. Strata keeps commits
    # single-parent to stay simple, recording the merge in the message
    # instead - see CONCEPTS_QA.md for why this is a deliberate trade-off.
    message = f"Merge branch '{their_branch}' into {branch}"
    commit_hash = commits.create_commit(tree_hash, our_commit, message, AUTHOR)
    if branch:
        refs.set_branch_commit(branch, commit_hash)
    print(f"Merge complete: [{commit_hash[:8]}] {message}")


COMMANDS = {
    "init": cmd_init,
    "hash-object": cmd_hash_object,
    "cat-file": cmd_cat_file,
    "add": cmd_add,
    "status": cmd_status,
    "commit": cmd_commit,
    "log": cmd_log,
    "branch": cmd_branch,
    "checkout": cmd_checkout,
    "diff": cmd_diff,
    "merge": cmd_merge,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python3 strata.py <command> [args]")
        print(f"Commands: {', '.join(COMMANDS)}")
        sys.exit(1)

    command = sys.argv[1]
    COMMANDS[command](sys.argv[2:])


if __name__ == "__main__":
    main()
