"""
objects.py — the content-addressable object store at the heart of Strata.

Read OVERVIEW.md, Milestone 1, before this file.

Every piece of content Strata ever stores (a file's contents, a directory
snapshot, a commit) is stored as an "object": a chunk of bytes named by the
SHA-1 hash of its own content. This is what "content-addressable" means -
the name of a thing IS a hash of the thing itself, so identical content
always produces the identical name, and you can't have two different
objects with the same name.
"""

import hashlib
import os
import zlib

STRATA_DIR = ".strata"
OBJECTS_DIR = os.path.join(STRATA_DIR, "objects")


def repo_path(*parts) -> str:
    return os.path.join(STRATA_DIR, *parts)


def hash_object(data: bytes, obj_type: str, write: bool = True) -> str:
    """Store `data` (of the given obj_type: 'blob', 'tree', or 'commit') and
    return its hash. This is the single most important function in the
    whole project - everything else is built on top of it.

    The stored bytes are: b"<type> <size>\\0<data>" - e.g. b"blob 13\\0hello world!!"
    Prefixing with type+size (like real Git does) means a blob containing
    the exact same bytes as a tree object would still hash to a DIFFERENT
    value, because the header differs - so there's no ambiguity about what
    kind of object a hash refers to.
    """
    header = f"{obj_type} {len(data)}\0".encode()
    full_data = header + data
    sha1 = hashlib.sha1(full_data).hexdigest()

    if write:
        obj_dir = repo_path("objects", sha1[:2])
        obj_path = os.path.join(obj_dir, sha1[2:])
        if not os.path.exists(obj_path):
            os.makedirs(obj_dir, exist_ok=True)
            with open(obj_path, "wb") as f:
                f.write(zlib.compress(full_data))

    return sha1


def read_object(sha1: str) -> tuple[str, bytes]:
    """Look up an object by its hash and return (obj_type, data)."""
    obj_path = repo_path("objects", sha1[:2], sha1[2:])
    if not os.path.exists(obj_path):
        raise ValueError(f"object {sha1} not found")

    with open(obj_path, "rb") as f:
        full_data = zlib.decompress(f.read())

    header, _, data = full_data.partition(b"\0")
    obj_type, _ = header.decode().split(" ", 1)
    return obj_type, data


def object_exists(sha1: str) -> bool:
    return os.path.exists(repo_path("objects", sha1[:2], sha1[2:]))


def init_repo() -> None:
    """Create the .strata directory skeleton (equivalent to `git init`)."""
    if os.path.exists(STRATA_DIR):
        raise ValueError(f"{STRATA_DIR} already exists - repo already initialized")
    os.makedirs(repo_path("objects"))
    os.makedirs(repo_path("refs", "heads"))
    with open(repo_path("HEAD"), "w") as f:
        f.write("ref: refs/heads/main\n")
