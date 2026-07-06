# Strata

A Git-like version control system built from scratch in Python: a content-addressable object store, a staging area, commit history, branching, an LCS-based diff algorithm, and a three-way merge with conflict detection — no external dependencies.

## Features

- Content-addressable object store (blobs, trees, commits) using SHA-1 hashing, mirroring how Git actually stores data
- Staging area (`add`) and a `status` command reporting staged / unstaged / untracked changes
- Full commit history with parent pointers, walkable via `log`
- Branching and `checkout`, including working-directory file restoration
- Line-based diffing via a Longest Common Subsequence (LCS) dynamic-programming algorithm
- Three-way merge (base / ours / theirs) with real conflict detection, not a naive overwrite

## Project layout

| File | Description |
|---|---|
| `objects.py` | Content-addressable object store: hash, compress, and store/retrieve any blob/tree/commit. |
| `index.py` | Staging area (`add`), stored as a JSON file. |
| `refs.py` | Branches and HEAD — small files pointing at commit hashes. |
| `trees.py` | Snapshots a whole directory structure as one (possibly nested) tree object. |
| `commits.py` | Commit objects, history traversal, and merge-base lookup. |
| `diff.py` | LCS-based line diff. |
| `merge.py` | Three-way merge with conflict detection. |
| `strata.py` | CLI entrypoint — `init`, `add`, `commit`, `log`, `branch`, `checkout`, `diff`, `status`, `merge`. |
| `tests.py` | Automated test suite. |

## Getting started

Requires Python 3.8+. No external dependencies. This is a CLI tool, run as `python3 strata.py <command>` from inside a project directory — same usage pattern as `git`.

**Run the tests:**
```
python3 tests.py        # Windows: python tests.py
```

**Try it on a real (throwaway) project:**
```
mkdir demo && cd demo
cp /path/to/strata/*.py .

python3 strata.py init
echo "hello" > file.txt
python3 strata.py add file.txt
python3 strata.py commit -m "first commit"
python3 strata.py log
```

**Branching and merging:**
```
python3 strata.py branch feature
python3 strata.py checkout feature
echo "changed on feature" > file.txt
python3 strata.py add file.txt
python3 strata.py commit -m "change on feature"

python3 strata.py checkout main
python3 strata.py merge feature
```

> On Windows, substitute `python` for `python3`, and run commands one line at a time rather than chaining with `&&` (unsupported on older Windows PowerShell).

## Verified behavior

Exercised end-to-end via the actual CLI, not just unit tests: init/add/commit/log, branch + checkout correctly switching working files, a non-conflicting merge auto-committing with all files from both branches present, and a genuinely conflicting merge (both branches editing the same file differently) correctly reported as a conflict rather than silently guessing.

## Design notes

- Uses a simplified single-parent commit format; real Git merge commits have two parents. Strata records the merge in the commit message instead — a deliberate simplification to keep the object format uniform.
- On a real conflict, the working file is left with "ours" as a starting point and the conflicting path is reported explicitly; it does not (yet) rewrite the file with inline `<<<<<<<` / `=======` / `>>>>>>>` markers the way real Git does.
- Objects are stored as JSON/plain text rather than Git's real binary formats, trading some space efficiency for a repository you can inspect directly.

A deeper write-up of the architecture, the algorithms involved, and the trade-offs behind each decision lives in [`learning-notes/`](learning-notes/).
