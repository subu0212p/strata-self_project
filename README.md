# Strata

A simplified Git built from scratch in Python — a content-addressable object store, staging area, commit history, branching, an LCS-based diff algorithm, and a three-way merge, built to deeply understand (and be able to explain in interviews) how version control actually works underneath `git commit`.

**This is a terminal tool, not a website.** Same as real Git — there's no GUI, you run `python3 strata.py <command>` from inside a project folder.

**Read in this order:**
1. `OVERVIEW.md` — what version control actually is, and a milestone-by-milestone explanation of what we built and why.
2. `CONCEPTS_QA.md` — interview-style Q&A for every concept, in the same order.
3. `RESUME_POINTS.md` — polished bullet points for your resume.

## Project layout

| File | What it is |
|---|---|
| `objects.py` | The content-addressable object store: hash + compress + store/retrieve any blob/tree/commit. |
| `index.py` | The staging area (`add`), stored as a simple JSON file. |
| `refs.py` | Branches and HEAD — small files pointing at commit hashes. |
| `trees.py` | Snapshotting a whole directory structure as one (possibly nested) tree object. |
| `commits.py` | Commit objects, plus walking commit history and finding a merge base. |
| `diff.py` | Line-based diff using a Longest Common Subsequence dynamic-programming algorithm. |
| `merge.py` | Three-way merge: base vs. ours vs. theirs, with real conflict detection. |
| `strata.py` | The CLI entrypoint — `init`, `add`, `commit`, `log`, `branch`, `checkout`, `diff`, `status`, `merge`. |
| `tests.py` | Automated tests for the core logic, using temporary directories (no real project needed to test against). |

## How to run it

**On Windows, use `python` instead of `python3` below** (Windows has no `python3` alias — just `python`). No other code changes needed; everything here is plain `os`/`hashlib`/`json`, all cross-platform (paths are already normalized so hashes match regardless of OS).

**Run each line below one at a time** rather than chaining with `&&` — older Windows PowerShell (as opposed to PowerShell 7+) doesn't support `&&` as a command separator, so chained commands can fail confusingly. Running one line, pressing Enter, then the next, works everywhere.

**1. Run the automated tests:**

Mac/Linux: `python3 tests.py`   |   Windows: `python tests.py`

You should see 10 `PASS` lines and "All tests passed."

**2. Try it on a real (throwaway) project:**
```
mkdir demo
cd demo
```
Then copy `objects.py`, `index.py`, `refs.py`, `trees.py`, `commits.py`, `diff.py`, `merge.py`, and `strata.py` into this `demo` folder (Mac/Linux: `cp /path/to/strata/*.py .`; Windows: copy them in File Explorer, or `copy ..\*.py .` from inside `demo`).
```
python strata.py init
echo hello > file.txt
python strata.py add file.txt
python strata.py status
python strata.py commit -m "first commit"
python strata.py log
```
(Mac/Linux: use `python3` instead of `python` in the four lines above.)

**3. Try branching and merging:**
```
python strata.py branch feature
python strata.py checkout feature
echo changed-on-feature > file.txt
python strata.py add file.txt
python strata.py commit -m "change on feature"

python strata.py checkout main
python strata.py merge feature
```

## Progress

- [x] Milestone 1: Content-addressable object store (init, hash-object, cat-file)
- [x] Milestone 2: Staging area (add)
- [x] Milestone 3: Tree objects (nested directory snapshots)
- [x] Milestone 4: Commit objects
- [x] Milestone 5: Log (history traversal)
- [x] Milestone 6: Branches and checkout
- [x] Milestone 7: Diff (LCS algorithm) and status
- [x] Milestone 8: Three-way merge with conflict detection

Verified end-to-end: init/add/commit/log all work, branching + checkout correctly switches working files, a non-conflicting merge auto-commits with all files from both branches present, and a genuinely conflicting merge (both branches editing the same file differently) is correctly reported as a conflict instead of silently guessing.

## Pushing this to GitHub

This project has its own local git history (one commit per milestone). To publish it:
1. Create a new **empty** repository on github.com (don't check "add a README" — we already have one).
2. Copy the commands GitHub shows you under "...or push an existing repository from the command line":
   ```
   git remote add origin https://github.com/<your-username>/strata.git
   git branch -M main
   git push -u origin main
   ```
3. Run those from inside this `strata` folder.
