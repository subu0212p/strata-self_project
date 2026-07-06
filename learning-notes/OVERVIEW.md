# Strata — Project Overview

Read this file first, before looking at any code. It explains *what* we're building and *why*, in plain English, one milestone at a time. Read a section fully before opening the matching code file.

---

## What is version control, actually?

Every time you save a new version of a file by hand — `essay_v1.docx`, `essay_v2_final.docx`, `essay_v2_FINAL_actually_final.docx` — you're doing a crude version of what a **version control system (VCS)** does automatically and properly. Git (and Strata, our simplified version of it) is a program that: (1) remembers every version of every file you've ever asked it to remember, (2) lets you jump back to any past version instantly, (3) lets multiple people work on the same project and combine (**merge**) their changes without overwriting each other's work.

You don't `import` Git into your code — like Redis, it's a separate program (or in this case, a command you run from a terminal: `git commit`, `git log`, etc.) that manages a hidden `.git` folder sitting next to your project files. Strata does the exact same thing with a `.strata` folder.

### Why this matters for your interviews

Every single engineer uses Git daily, but very few can explain what actually happens inside it — what a commit *is*, why two commits with identical content always get the identical ID, how a merge actually decides what to keep. Being able to explain these from first principles (because you built a working version yourself) is a genuinely rare and memorable thing to bring into an interview, and it's also just useful DSA content: this project uses hash tables (again), tree/graph traversal, and a classic dynamic programming algorithm (for diffing), all in service of something every interviewer already understands the value of.

### Is this a website? What does it look like when it runs?

No — like CacheForge, this is a terminal tool, exactly like real Git. You run `python3 strata.py <command>` from inside a project folder, the same way you'd run `git <command>`. There's no GUI, because Git itself doesn't have one either (GUIs like GitHub Desktop are separate programs built *on top of* Git).

---

## What we built, milestone by milestone

### Milestone 1: The Object Store (init, hash-object, cat-file)

**What is "content-addressable storage," in plain English?** Normally, you name a file, and the name is separate from what's inside it — you could rename `notes.txt` to `stuff.txt` without changing a single byte inside it. Content-addressable storage flips this: the **name of a stored object is a hash (a fixed-length fingerprint) computed from its own content.** If two pieces of content are byte-for-byte identical, they will *always* produce the identical hash and therefore the identical name — and if even one byte differs, the hash comes out completely different.

**What we built:** `objects.py`'s `hash_object()` takes any bytes, prepends a small header (`blob 13\0` — the type and size), computes the SHA-1 hash of the whole thing, and saves it (compressed) at `.strata/objects/<first 2 hash chars>/<remaining hash chars>`. `read_object()` does the reverse: given a hash, decompress and return the original content. `strata.py init` creates the `.strata` folder skeleton.

**Why prepend a type+size header before hashing?** So a blob (file content) and a tree (directory listing) that happen to contain the exact same bytes still get *different* hashes, because their headers differ. Without this, two unrelated kinds of objects could collide and be mistaken for each other.

**Why does storing identical content only once matter?** If you have 50 copies of the same unchanged file across 50 different commits, content-addressable storage means it's physically stored on disk exactly *once* — every commit's tree just points at the same existing hash. This is a huge part of why Git repos don't balloon in size just because history gets long.

---

### Milestone 2: The Staging Area (add)

**What problem does staging solve?** Without it, every single file save would have to instantly become a permanent part of history, which is far too rigid — you often want to build up a *set* of related changes (across several files) before bundling them into one meaningful commit. The **index** (Git's internal name for the staging area) is a holding area: `strata add <file>` says "this file's current content is ready to be part of the next commit," without actually creating that commit yet.

**What we built:** `index.py` stores the staging area as a simple JSON file (`.strata/index`) mapping each staged file path to the hash of its content (already saved as a blob via `hash_object`). `strata add <file>` reads the file, stores it as a blob, and records the mapping.

**Why JSON instead of Git's real binary index format?** Same reasoning as CacheForge's `dump.json` — you can open `.strata/index` and actually read what's staged, which is worth far more for a learning project than the performance Git's binary format buys at massive scale.

---

### Milestone 3: Tree Objects (snapshotting a whole directory)

**What's missing if we only have blobs?** A blob is just content — it has no idea what file name it belongs to, or what folder it's in. You need something that says "the file named `main.py` in this directory has this content, and the subdirectory named `src` looks like *this*." That's a **tree** object: a sorted list of entries, each one either a file (pointing at a blob) or a subdirectory (pointing at *another tree*).

**What we built:** `trees.py`'s `build_tree_from_index()` takes the staged path -> blob-hash mapping and groups it by directory, recursively building a tree object for every folder level, then returns the hash of the top (root) tree. `read_tree_flat()` does the reverse — given a tree hash, walk it (and every subtree inside it) and return the full flat `{path: blob_hash}` mapping.

**Why sort entries by name before hashing the tree?** So that adding the exact same two files in a different order still produces the *same* tree hash — the tree's identity should depend only on its contents, never on the order you happened to `add` things in. This is directly tested in `tests.py` (`test_tree_same_content_same_hash`).

**Why do trees pointing at other trees matter?** It's what lets one single hash (the "root tree") represent an entire nested folder structure of any depth, and why two completely different projects with identical file structure and content would produce an identical root tree hash — a nice, sometimes surprising consequence of content-addressing everything.

---

### Milestone 4: Commit Objects

**What does a commit actually add on top of a tree?** A tree only says "here's what the files looked like." A **commit** wraps a tree with: *when* this snapshot was taken, *who* took it, *why* (the commit message), and — critically — a pointer to the **parent commit** that came before it. That parent pointer is what turns a pile of independent snapshots into a connected *history* you can walk backwards through.

**What we built:** `commits.py`'s `create_commit()` builds a commit object referencing a tree hash, an optional parent commit hash, an author string, a timestamp, and a message. `strata commit -m "message"` in `cli.py` ties this together: it reads the index, builds a tree from it (Milestone 3), reads the current branch's last commit as the parent, creates the new commit, and moves the branch pointer forward to it.

**Why refuse to create a commit if the tree is identical to the parent's tree?** There's no point recording "nothing changed" as a new point in history — `cli.py`'s commit command checks for this and prints a friendly message instead of creating a no-op commit, matching real Git's behavior.

---

### Milestone 5: Log (walking history)

**What we built:** `commits.walk_history()` starts at a given commit and repeatedly follows the `parent` pointer, yielding each commit along the way, until it reaches a commit with no parent (the very first commit ever made). `strata log` calls this starting from HEAD and prints each commit's hash, author, and message.

**Why is this the "graph traversal" part of the project worth naming as such?** Structurally, a commit history is a *linked list at minimum* (each commit points to exactly one parent) and a full *directed acyclic graph* once branching and merging are involved (Milestones 6 and 8), because a merge commit can have more than one parent. Walking it with `walk_history` is the same pattern as any linked-list/graph traversal you'd be asked about in a DSA interview — just applied to something concrete you can point at.

---

### Milestone 6: Branches and Checkout

**What is a branch, really?** People often imagine branches as some special, heavyweight structure. They're not — a branch is just a small text file containing a single commit hash, stored at `.strata/refs/heads/<branch name>`. `main` is a branch. Creating a new branch (`strata branch feature-x`) just copies the current commit hash into a new file with that name. The only thing that makes a branch feel "active" is `HEAD` — a special file that says "right now, follow *this* branch."

**What we built:** `refs.py` manages reading/writing branch files and `HEAD`. `strata checkout <branch>` points `HEAD` at that branch, then reads that branch's commit's tree (Milestone 3's `read_tree_flat`) and overwrites the actual files in your working directory to match — so switching branches really does change what files you see on disk, exactly like real Git.

**Why does a new commit "move the branch pointer forward" rather than modifying the commit it replaces?** Commits are immutable once created (their hash is derived from their content — changing anything would just produce a *different* commit with a different hash, not modify the old one). A branch is simply "whichever commit is currently the tip" — committing new work means writing a brand-new commit object and updating the branch file to point at it, leaving every previous commit untouched and still reachable by hash.

---

### Milestone 7: Diff and Status

**What problem does diff solve?** Sometimes you don't want to see the *whole* file, just *what changed* between two versions. **Diff** computes the minimal set of line insertions/deletions that turns version A into version B.

**How we actually built the diff (Longest Common Subsequence):** `diff.py` uses a classic dynamic programming algorithm. The key insight: if you can find the **longest sequence of lines that appears in both versions, in the same relative order** (the "longest common subsequence," or LCS), then every line *not* part of that shared subsequence is exactly what changed — either removed from A or added in B. We build an `n × m` table (`n`, `m` = number of lines in each version) where each cell answers "what's the LCS length using only the lines from here onward in both versions," filled in from the bottom-right corner backwards, then walk that table from the top-left to reconstruct the actual diff.

**Why is this genuinely useful DSA content?** LCS is one of the most commonly taught dynamic programming problems precisely because it has a real, tangible application — this is it. Being able to say "I implemented an LCS-based diff algorithm for my version control clone" and then actually explain the DP table is a strong, concrete answer to "tell me about a DP problem you've solved."

**What does `strata diff` actually compare?** The current working-directory file against the last commit — not the staged index against the last commit. This wasn't the original behavior: the first version compared staged-vs-committed only, which meant editing a file without running `add` first made `diff` print nothing at all, a genuinely confusing result caught by testing this end-to-end rather than just reading the code. Real Git actually splits this into two separate commands (`git diff` for working-tree-vs-index, `git diff --cached` for index-vs-HEAD); Strata collapses this into one "show me what's changed since my last commit" command, and leans on `status` to report the finer staged/unstaged/untracked distinction separately.

**What we built for `status`:** compares three things for every file — what's in the working directory right now, what's staged in the index, and what's in the last commit — and reports which files are staged-but-uncommitted, modified-but-unstaged, or completely untracked, the same three buckets real `git status` reports.

---

### Milestone 8: Merge (three-way merge)

**What makes merging hard?** If two branches never touched the same file, combining them is trivial — just take the union of both sets of changes. The hard case is when **both branches changed the same file** — Strata needs a principled way to decide whether that's actually a conflict, or whether one side's change can just be safely kept.

**The three-way merge algorithm, in plain English:** find the **merge base** — the most recent commit that both branches share as a common ancestor — and compare each file across three versions: the base, "ours," and "theirs." For each file: if only one side changed it since the base, take that side (no conflict — the other side simply didn't touch it). If both sides changed it to the *same* new content, take it (no conflict — you both made the same edit independently). If both sides changed it to *different* content, that's a genuine **conflict** that needs a human to resolve.

**What we built:** `commits.find_merge_base()` walks both branches' histories (Milestone 5's `walk_history`) and returns the first commit hash common to both. `merge.merge_trees()` implements the three-way comparison logic above. `strata merge <branch>` ties it together, updates your working files, and — if there were no conflicts — creates a merge commit automatically; if there were conflicts, it reports by name exactly which files need manual attention instead of pretending the merge fully succeeded.

**What exactly happens to a conflicted file's content on disk?** `merge_trees()` leaves "ours" in place as the working file's content, so there's something concrete to start editing from — but the command does NOT auto-create a merge commit for a conflicted path, and it prints `CONFLICT: <path>` so you know exactly which files still need attention. This is a real, honest gap worth naming directly: real Git instead rewrites the file in place with inline `<<<<<<< / ======= / >>>>>>>` markers showing both sides at once, which is strictly more helpful than just leaving "ours." Not building that is a deliberate scoping choice, not something to claim is already handled.

**A scoping decision worth being upfront about:** real Git merge commits have *two* parents (recording that history split and rejoined). To keep Strata's commit format simple (Milestone 4 gives every commit exactly one parent field), our merge commits record the merge in the message text instead of as a second parent pointer. This is a real, explainable simplification — not an oversight — and a good example of "what would you do differently with more time" if an interviewer asks.

**What we built for testing:** `tests.py` covers the object store, tree building (including that identical content always produces identical hashes regardless of order), commit history walking, the LCS diff algorithm, and both the no-conflict and real-conflict paths of the three-way merge — all without needing a real file-system project to test against, using temporary directories that get created and cleaned up per test. On top of the unit tests, the CLI itself was exercised end-to-end (init, add, commit, branch, checkout, a non-conflicting merge, and a genuinely conflicting merge) to catch bugs that only show up in how the commands are wired together, not in the underlying functions alone — which is exactly how the `diff` bug above was actually found.
