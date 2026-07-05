"""
Automated tests for Strata's core logic — run with: python3 tests.py

Each test runs inside a fresh temporary directory (see TempRepo below), so
tests never interfere with each other or with a real .strata repo sitting
in this project folder.
"""

import os
import shutil
import tempfile

import objects
import commits
import diff as diff_mod
import merge as merge_mod
import trees


class TempRepo:
    """Context manager: creates a temp dir, cd's into it, inits a strata
    repo there, and cleans up afterward on exit - so every test starts
    from a known-empty repo with no leftover state from earlier tests."""

    def __enter__(self):
        self.old_cwd = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        os.chdir(self.tmp)
        objects.init_repo()
        return self

    def __exit__(self, *exc):
        os.chdir(self.old_cwd)
        shutil.rmtree(self.tmp, ignore_errors=True)


def test_hash_object_is_deterministic():
    with TempRepo():
        h1 = objects.hash_object(b"hello world", "blob")
        h2 = objects.hash_object(b"hello world", "blob")
        assert h1 == h2, "identical content must hash identically"
        h3 = objects.hash_object(b"different content", "blob")
        assert h1 != h3
        print("test_hash_object_is_deterministic: PASS")


def test_read_object_roundtrip():
    with TempRepo():
        h = objects.hash_object(b"round trip me", "blob")
        obj_type, data = objects.read_object(h)
        assert obj_type == "blob"
        assert data == b"round trip me"
        print("test_read_object_roundtrip: PASS")


def test_tree_same_content_same_hash():
    with TempRepo():
        blob_a = objects.hash_object(b"content A", "blob")
        blob_b = objects.hash_object(b"content B", "blob")
        tree1 = trees.build_tree_from_index({"a.txt": blob_a, "b.txt": blob_b})
        tree2 = trees.build_tree_from_index({"b.txt": blob_b, "a.txt": blob_a})
        assert tree1 == tree2, "tree hash must not depend on dict/insertion order"
        print("test_tree_same_content_same_hash: PASS")


def test_tree_nested_directories():
    with TempRepo():
        blob = objects.hash_object(b"nested file", "blob")
        tree_hash = trees.build_tree_from_index({"src/utils/helper.py": blob})
        flat = trees.read_tree_flat(tree_hash)
        assert flat == {"src/utils/helper.py": blob}
        print("test_tree_nested_directories: PASS")


def test_commit_and_log():
    with TempRepo():
        blob1 = objects.hash_object(b"v1", "blob")
        tree1 = trees.build_tree_from_index({"file.txt": blob1})
        c1 = commits.create_commit(tree1, None, "first commit", "Test <t@example.com>")

        blob2 = objects.hash_object(b"v2", "blob")
        tree2 = trees.build_tree_from_index({"file.txt": blob2})
        c2 = commits.create_commit(tree2, c1, "second commit", "Test <t@example.com>")

        history = list(commits.walk_history(c2))
        assert [h for h, _ in history] == [c2, c1]
        assert history[0][1]["message"] == "second commit"
        assert history[1][1]["parent"] is None
        print("test_commit_and_log: PASS")


def test_diff_detects_changes():
    old = ["line1", "line2", "line3"]
    new = ["line1", "line2-changed", "line3", "line4"]
    result = diff_mod.diff_lines(old, new)
    tags = [tag for tag, _ in result]
    assert "-" in tags and "+" in tags and " " in tags
    removed = [line for tag, line in result if tag == "-"]
    added = [line for tag, line in result if tag == "+"]
    assert "line2" in removed
    assert "line2-changed" in added
    assert "line4" in added
    print("test_diff_detects_changes: PASS")


def test_diff_identical_lines_no_changes():
    lines = ["same", "same2"]
    result = diff_mod.diff_lines(lines, lines)
    assert all(tag == " " for tag, _ in result)
    print("test_diff_identical_lines_no_changes: PASS")


def test_merge_no_conflict_both_sides_different_files():
    base = {"a.txt": "hashA"}
    ours = {"a.txt": "hashA", "b.txt": "hashB"}       # we added b.txt
    theirs = {"a.txt": "hashA", "c.txt": "hashC"}     # they added c.txt
    merged, conflicts = merge_mod.merge_trees(base, ours, theirs)
    assert conflicts == []
    assert merged == {"a.txt": "hashA", "b.txt": "hashB", "c.txt": "hashC"}
    print("test_merge_no_conflict_both_sides_different_files: PASS")


def test_merge_detects_real_conflict():
    base = {"a.txt": "hashBase"}
    ours = {"a.txt": "hashOurs"}
    theirs = {"a.txt": "hashTheirs"}
    merged, conflicts = merge_mod.merge_trees(base, ours, theirs)
    assert conflicts == ["a.txt"]
    print("test_merge_detects_real_conflict: PASS")


def test_merge_base_finds_common_ancestor():
    with TempRepo():
        blob = objects.hash_object(b"base content", "blob")
        tree_base = trees.build_tree_from_index({"f.txt": blob})
        c_base = commits.create_commit(tree_base, None, "base", "T <t@e.com>")

        blob_a = objects.hash_object(b"branch a", "blob")
        tree_a = trees.build_tree_from_index({"f.txt": blob_a})
        c_a = commits.create_commit(tree_a, c_base, "branch a commit", "T <t@e.com>")

        blob_b = objects.hash_object(b"branch b", "blob")
        tree_b = trees.build_tree_from_index({"f.txt": blob_b})
        c_b = commits.create_commit(tree_b, c_base, "branch b commit", "T <t@e.com>")

        assert commits.find_merge_base(c_a, c_b) == c_base
        print("test_merge_base_finds_common_ancestor: PASS")


if __name__ == "__main__":
    test_hash_object_is_deterministic()
    test_read_object_roundtrip()
    test_tree_same_content_same_hash()
    test_tree_nested_directories()
    test_commit_and_log()
    test_diff_detects_changes()
    test_diff_identical_lines_no_changes()
    test_merge_no_conflict_both_sides_different_files()
    test_merge_detects_real_conflict()
    test_merge_base_finds_common_ancestor()
    print("\nAll tests passed.")
