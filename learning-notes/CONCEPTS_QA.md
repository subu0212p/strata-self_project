# Interview Q&A — Strata

Read the matching section in `OVERVIEW.md` first. Then use this file to test yourself — cover the "A:" with your hand and try answering in your own words before reading it.

---

## Milestone 1: The Object Store

**Q: What does "content-addressable storage" mean?**
A: The name/identifier of a stored object is a hash computed from the object's own content, instead of an arbitrary name someone chose. Identical content always produces the identical hash; any difference in content produces a completely different hash. This is why Git (and Strata) can immediately tell whether two files, anywhere in history, are byte-for-byte identical — their hashes would match.

**Q: Why prepend a "type + size" header before hashing the content?**
A: So a blob and a tree that happen to contain identical raw bytes still hash to different values, since their headers differ. Without it, two different *kinds* of objects could theoretically collide and be mistaken for each other.

**Q: Why store objects compressed?**
A: Source code and text compress well, and a real repository can accumulate a huge number of objects over its history — compression keeps the `.strata`/`.git` folder from growing much faster than necessary. It's a straightforward space/CPU trade-off.

**Q: What data structure is the object store, fundamentally?**
A: A hash table/hash map — the hash of the content is the key, and the compressed content is the value, just stored as files-on-disk instead of an in-memory dict (`.strata/objects/<first 2 chars>/<rest>` acts like a bucket structure, so no single directory ends up with millions of files in it).

---

## Milestone 2: The Staging Area

**Q: Why have a staging area at all — why not just commit the whole working directory every time?**
A: Staging lets you build up a deliberate, meaningful *set* of changes (possibly touching several files) before bundling them into one commit with one clear message, instead of being forced to commit every single save immediately or lose track of what changed. It's the difference between "one commit per keystroke" and "one commit per logical change."

**Q: What's actually inside the index right before a commit?**
A: A mapping from file path to the hash of a blob that's already been written to the object store — `add` doesn't just note "this file changed," it immediately hashes and stores the content, so by the time you commit, all the content already safely exists as objects; committing just has to build a tree pointing at them.

---

## Milestone 3: Tree Objects

**Q: Why does a tree need to store entries in sorted order?**
A: So that adding the same files in a different order always produces the identical tree hash. If order mattered, two directories with identical contents could hash differently just because of the sequence you happened to `add` things in — that would break the "identical content -> identical hash" guarantee everything else depends on.

**Q: How does Strata represent nested directories with only one type of "tree" object?**
A: Recursively — a tree entry for a subdirectory doesn't inline that subdirectory's contents, it just stores the *hash of another tree object* representing that subdirectory. `read_tree_flat` recurses into every subtree it finds to reconstruct the full nested path structure.

**Q: What's the practical benefit of two different commits sharing unchanged files being stored only once?**
A: Massive space savings — if you have 500 commits and a particular file never changed across all of them, it's stored on disk exactly once; every one of those 500 commits' trees just references the same existing blob hash.

---

## Milestone 4: Commits

**Q: What's the essential difference between a tree and a commit?**
A: A tree only describes *what the files looked like* at one point. A commit wraps a tree with *who, when, why* (author, timestamp, message) and, critically, a pointer to the *parent* commit — turning an isolated snapshot into a connected point in a history you can walk backwards through.

**Q: Why are commits immutable — why can't you edit a past commit in place?**
A: A commit's hash is derived from its own content (its tree hash + parent hash + message + author). Changing anything about it — even fixing a typo in the message — would produce a completely different hash, meaning a *new* commit object, not a modification of the old one. The old commit object still exists unchanged in the object store; you'd just stop pointing at it.

**Q: Why does the commit command check whether the new tree matches the parent's tree before committing?**
A: To avoid creating a meaningless "nothing changed" commit in history, matching real Git's behavior of refusing empty commits by default.

---

## Milestone 5: Log

**Q: What data structure is a commit history, structurally?**
A: At minimum a singly linked list (each commit points to exactly one parent) — and once merges exist (Milestone 8), it becomes a directed acyclic graph, since a commit can be reachable via more than one path once histories have split and rejoined.

**Q: How does `log` know when to stop?**
A: It follows the `parent` pointer from commit to commit until it reaches a commit whose parent is `None` — the very first commit ever made in that history, which by definition has nothing before it.

---

## Milestone 6: Branches and Checkout

**Q: What is a Git branch, structurally?**
A: Just a small file containing a single commit hash. Nothing more. Creating a branch costs almost nothing because it's not copying any files or history — it's writing one hash into one small new file.

**Q: What does HEAD actually track?**
A: Which branch is currently "active" — normally HEAD contains a pointer like `ref: refs/heads/main` rather than a raw commit hash, so that making a new commit knows which branch's file to update. If HEAD instead holds a raw commit hash directly, that's a "detached HEAD" state — you're looking at a specific commit without any branch tracking it.

**Q: Why does checking out a branch actually rewrite files on disk?**
A: Because "switching branches" has to mean something concrete — the whole point is to let you look at (and work on) a different version of the project. `checkout` reads the target commit's tree, flattens it to a path->blob mapping, and overwrites your actual working files to match that snapshot exactly.

---

## Milestone 7: Diff and Status

**Q: Explain the LCS-based diff algorithm.**
A: The Longest Common Subsequence of the two versions' lines is the largest set of lines that appear in both, in the same relative order. Everything in version A that ISN'T part of that shared subsequence was removed; everything in version B that isn't part of it was added. We compute this with a dynamic programming table where `table[i][j]` holds "the LCS length using only lines from index i onward in A and index j onward in B," filled in from the bottom-right corner backward so every cell can be computed from cells we've already filled in.

**Q: What's the time and space complexity of this diff algorithm?**
A: O(n × m) for both time and space, where n and m are the number of lines in each version — we fill an (n+1) × (m+1) table, one cell at a time, each in constant time.

**Q: What are the three buckets `status` reports, and what does each mean?**
A: "Changes to be committed" (staged, and different from what's in the last commit — this is what the next commit would include), "Changes not staged for commit" (the working file differs from what's staged or last committed — you've edited it but haven't run `add` again), and "Untracked files" (exists in the working directory but was never staged or committed at all).

**Q: Does `diff` compare the working directory or the staged index against the last commit?**
A: The working directory, directly — a deliberate choice. Earlier this compared the staged index against the last commit, which meant editing a file without running `add` first made `diff` print nothing at all, a surprising and confusing result for anyone testing this live. Real Git actually splits this into two separate commands (`git diff` for working-tree-vs-index, `git diff --cached` for index-vs-HEAD); collapsing that into one "just show me what changed since my last commit" command is simpler for a beginner tool, and `status` still reports the separate staged/unstaged/untracked buckets for anyone who needs that finer distinction.

---

## Milestone 8: Merge

**Q: Walk me through the three-way merge algorithm.**
A: First, find the merge base — the most recent commit both branches share as a common ancestor, found by collecting all of one branch's ancestors and walking the other branch's history until hitting a match. Then, for every file across all three snapshots (base, ours, theirs): if only one side changed it since the base, take that side; if both sides changed it to the same content, take it; if both changed it to genuinely different content, flag it as a conflict requiring manual resolution.

**Q: Why is the merge base necessary — why not just directly compare "ours" and "theirs"?**
A: Without the base, you can't distinguish "we both happened to make the same edit" from "we both made different edits," or tell whether a difference between our version and theirs represents new work on our side, their side, or both. The base is the reference point that makes "who actually changed what" answerable.

**Q: Real Git merge commits have two parents. Why does Strata's merge commit only have one?**
A: A deliberate scoping simplification — Strata's commit format (Milestone 4) only has room for a single `parent` field, by design, to keep the object format simple. Rather than complicate that format for one feature, the merge is recorded in the commit *message* text instead. This is a real trade-off worth naming directly if asked "what would you improve given more time" — the answer is "extend the commit format to support multiple parents, so merge history is structurally recorded, not just described in text."

**Q: How did you actually verify the merge logic works, both for the conflict and no-conflict cases?**
A: Two ways: unit tests in `tests.py` cover `merge_trees()` directly with constructed base/ours/theirs dictionaries for both the clean-merge and conflicting-merge cases; and a full end-to-end run through the actual CLI — creating two branches, making non-conflicting changes on each (different files), confirming a clean auto-merge commit with all files present, then separately making the two branches edit the *same* file differently and confirming `merge` correctly reports the conflict by name instead of silently creating a merge commit that pretends nothing went wrong.

**Q: When a real conflict happens, what actually ends up in the working file — and is that "silently picking a side"?**
A: `merge_trees()` (see `merge.py`) leaves "ours" as the file's content on disk for a conflicting path, so you have *something* to start editing rather than a missing or empty file. That's not nothing, but it's also not silent: the command prints `CONFLICT: <path>` explicitly and does not create an auto-merge commit for it — you still have to manually edit the file (using `strata cat-file` or checking out the other branch to see "theirs") and re-`add` + `commit` yourself. Real Git instead rewrites the file in place with inline `<<<<<<< / ======= / >>>>>>>` markers showing both versions at once, which is strictly more helpful. Not implementing that is a genuine, honest scoping gap here — a good, specific answer to "what would you improve with more time," not something to gloss over as already-solved.
