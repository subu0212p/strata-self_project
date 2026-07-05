"""
trees.py — snapshotting a whole directory structure as one object.

Read OVERVIEW.md, Milestone 3, before this file.

A blob only stores one file's content - it has no idea what its own name
is, or what directory it lives in. A "tree" object is what adds that: a
sorted list of entries, each one a (mode, type, hash, name) tuple, where
`type` is "blob" for a file or "tree" for a subdirectory. Trees can point
to other trees, which is how a single tree hash can represent an entire
nested directory structure - and why two commits with identical file
contents everywhere always produce the exact same tree hash, even in
totally different projects.
"""

from objects import hash_object, read_object


def _parse_tree(data: bytes) -> list[tuple[str, str, str, str]]:
    entries = []
    for line in data.decode().splitlines():
        if not line:
            continue
        mode, obj_type, sha1, name = line.split(" ", 3)
        entries.append((mode, obj_type, sha1, name))
    return entries


def _serialize_tree(entries: list[tuple[str, str, str, str]]) -> bytes:
    # sorted by name so identical directory contents always hash identically,
    # regardless of the order files happened to be added in
    lines = [
        f"{mode} {obj_type} {sha1} {name}"
        for mode, obj_type, sha1, name in sorted(entries, key=lambda e: e[3])
    ]
    text = "\n".join(lines) + "\n" if lines else ""
    return text.encode()


def build_tree_from_index(index: dict) -> str:
    """index: {"src/foo.py": blob_hash, "README.md": blob_hash, ...}
    Returns the hash of the root tree, building any nested subtrees needed
    along the way."""
    root: dict = {}
    for path, blob_hash in index.items():
        parts = path.split("/")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = blob_hash

    return _write_tree_node(root)


def _write_tree_node(node: dict) -> str:
    entries = []
    for name, value in node.items():
        if isinstance(value, dict):
            subtree_hash = _write_tree_node(value)
            entries.append(("40000", "tree", subtree_hash, name))
        else:
            entries.append(("100644", "blob", value, name))
    data = _serialize_tree(entries)
    return hash_object(data, "tree")


def read_tree_flat(tree_hash: str, prefix: str = "") -> dict:
    """Flatten a tree (and all its subtrees) back into {path: blob_hash},
    the inverse of build_tree_from_index. Used by checkout/diff/merge to
    know what files a given commit's tree actually contains."""
    result = {}
    _, data = read_object(tree_hash)
    for mode, obj_type, sha1, name in _parse_tree(data):
        full_path = f"{prefix}{name}"
        if obj_type == "tree":
            result.update(read_tree_flat(sha1, prefix=f"{full_path}/"))
        else:
            result[full_path] = sha1
    return result
