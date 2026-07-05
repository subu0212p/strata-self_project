"""
merge.py — three-way merge: combining two branches using their common
ancestor as the reference point for "what actually changed."

Read OVERVIEW.md, Milestone 8, before this file.
"""

from commits import read_commit, find_merge_base
from trees import read_tree_flat


def merge_trees(base_files: dict, ours_files: dict, theirs_files: dict):
    """Returns (merged_files, conflicts) where merged_files is {path: blob_hash}
    and conflicts is a list of paths that need manual resolution.

    For each file path across all three snapshots:
      - both sides agree on the current content (including both deleting
        it) -> trivially keep that
      - only we changed it since base -> keep our version
      - only they changed it since base -> take their version
      - BOTH changed it, to different things -> real conflict
    This mirrors exactly how Git decides whether it can auto-merge a file
    or needs to ask a human to resolve it.
    """
    all_paths = set(base_files) | set(ours_files) | set(theirs_files)
    merged = {}
    conflicts = []

    for path in all_paths:
        base = base_files.get(path)
        ours = ours_files.get(path)
        theirs = theirs_files.get(path)

        if ours == theirs:
            if ours is not None:
                merged[path] = ours
            continue

        if ours == base:
            # we didn't touch it since base; take their side (even if that's a deletion)
            if theirs is not None:
                merged[path] = theirs
            continue

        if theirs == base:
            # they didn't touch it since base; keep our side
            if ours is not None:
                merged[path] = ours
            continue

        # both sides changed it, to different things
        conflicts.append(path)
        if ours is not None:
            merged[path] = ours  # keep ours as the working-copy starting point

    return merged, conflicts


def three_way_merge(our_commit: str, their_commit: str):
    base_hash = find_merge_base(our_commit, their_commit)
    if base_hash is None:
        raise ValueError("no common ancestor found - these histories are unrelated")

    base_tree = read_commit(base_hash)["tree"]
    our_tree = read_commit(our_commit)["tree"]
    their_tree = read_commit(their_commit)["tree"]

    base_files = read_tree_flat(base_tree)
    our_files = read_tree_flat(our_tree)
    their_files = read_tree_flat(their_tree)

    return merge_trees(base_files, our_files, their_files)
