#!/usr/bin/env python3
"""Gather a concern's commits into a contiguous block and advance it.

Usage: gather.py <base> <concern-sha>... [--head REF]

Replays <base>..<head> (default HEAD) in memory with `git merge-tree`,
touching neither the worktree nor any ref, and moves commits one
adjacent swap at a time:

  Gather   Each later concern commit moves back to the end of the block.
           A commit N that blocks it moves to before the block instead.
  Advance  The block moves earlier past each commit before it, until a
           swap conflicts or the block reaches <base>.

Prints JSON on stdout:

  {"status": "gathered", "result": <sha>, "order": [...],
   "block": [<first>, <last>], "advance_blocked_by": <sha|null>}
      The rewritten history is <result>, a commit chain on <base> with
      the original authors and messages and the same final tree as
      <head>. Adopt it with `git reset --keep <result>`.

  {"status": "entangled", "commit": <N>, "blocks": <C>,
   "conflicts_with": <sha>, "paths": [...], "order": [...]}
      N blocks concern commit C and cannot move before the block: its
      move conflicted with conflicts_with on paths. Split N or absorb
      it into the concern, then rerun with the new shas.

Each order entry is {"sha", "subject", "concern"}. Exit status: 0
gathered, 2 entangled, 1 usage or repository error.
"""
import argparse
import json
import os
import subprocess
import sys


def git(*args, input=None, check=True):
    r = subprocess.run(["git", *args], input=input, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit("git {} failed: {}".format(" ".join(args), r.stderr.strip()))
    return r


class Replay:
    """Applies commit sequences onto a base tree, memoizing every prefix."""

    def __init__(self, base):
        self.cache = {(): (git("rev-parse", base + "^{tree}").stdout.strip(), None)}

    def apply(self, seq):
        """Return (tree, None) or (None, (commit, paths)) for the first conflict."""
        seq = tuple(seq)
        if seq in self.cache:
            return self.cache[seq]
        tree, err = self.apply(seq[:-1])
        if err is None:
            c = seq[-1]
            r = git("merge-tree", "--write-tree", "--name-only", "--no-messages",
                    "--merge-base=" + c + "^", tree, c, check=False)
            lines = r.stdout.split("\n")
            if r.returncode == 0:
                tree = lines[0]
            elif r.returncode == 1:
                tree, err = None, (c, [p for p in lines[1:] if p])
            else:
                sys.exit("merge-tree failed on {}: {}".format(c, r.stderr.strip()))
        self.cache[seq] = (tree, err)
        return tree, err


def move(replay, seq, i, j):
    """Move seq[i] to index j one adjacent swap at a time.

    Return (sequence, None), or (None, (neighbor, paths)) for the first
    swap that conflicts, naming the commit seq[i] was swapped past.
    """
    step = -1 if j < i else 1
    cur = list(seq)
    while i != j:
        cur[i], cur[i + step] = cur[i + step], cur[i]
        _, err = replay.apply(cur)
        if err:
            return None, (cur[i], err[1])
        i += step
    return cur, None


def gather(replay, seq, concern):
    """Return (sequence, first, end, entanglement); the block is seq[first:end]."""
    seq = list(seq)
    first = next(i for i, c in enumerate(seq) if c in concern)
    end = first + 1
    while True:
        later = [i for i in range(end, len(seq)) if seq[i] in concern]
        if not later:
            return seq, first, end, None
        ci = later[0]
        while ci > end:
            moved, _ = move(replay, seq, ci, ci - 1)
            if moved:
                seq, ci = moved, ci - 1
                continue
            n = ci - 1
            moved, err = move(replay, seq, n, first)
            if not moved:
                return seq, first, end, {"commit": seq[n], "blocks": seq[ci],
                                         "conflicts_with": err[0], "paths": err[1]}
            seq, first, end = moved, first + 1, end + 1
        end += 1


def advance(replay, seq, first, end):
    """Move the block seq[first:end] earlier past each commit before it.

    Return (sequence, first, end, the commit that stopped it or None).
    """
    while first > 0:
        moved, _ = move(replay, seq, first - 1, end - 1)
        if not moved:
            return seq, first, end, seq[first - 1]
        seq, first, end = moved, first - 1, end - 1
    return seq, first, end, None


def recommit(source, tree, parent, message=None):
    """Commit tree on parent with source's author and, unless given, its message."""
    name, email, date, msg = git("log", "-1", "--format=%an%x00%ae%x00%aI%x00%B", source).stdout.split("\x00", 3)
    msg = message or msg
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": date}
    r = subprocess.run(["git", "commit-tree", tree, "-p", parent, "-F", "-"], input=msg,
                       capture_output=True, text=True, env={**os.environ, **env})
    if r.returncode:
        sys.exit("commit-tree failed: " + r.stderr.strip())
    return r.stdout.strip()


def commit_chain(replay, base, seq):
    parent = git("rev-parse", base + "^{commit}").stdout.strip()
    for i, c in enumerate(seq):
        parent = recommit(c, replay.apply(seq[:i + 1])[0], parent)
    return parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("concern", nargs="+")
    p.add_argument("--head", default="HEAD")
    a = p.parse_args()

    seq = git("rev-list", "--reverse", "--no-merges", a.base + ".." + a.head).stdout.split()
    if git("rev-list", "--count", "--merges", a.base + ".." + a.head).stdout.strip() != "0":
        sys.exit("Expected a linear range, got merge commits in {}..{}.".format(a.base, a.head))
    concern = set()
    for c in a.concern:
        full = git("rev-parse", "--verify", c + "^{commit}").stdout.strip()
        if full not in seq:
            sys.exit("Expected a commit in {}..{}, got {}.".format(a.base, a.head, c))
        concern.add(full)

    replay = Replay(a.base)
    seq, first, end, tangle = gather(replay, seq, concern)
    subjects = {c: git("log", "-1", "--format=%s", c).stdout.strip() for c in seq}
    short = lambda c: c[:10]
    entries = lambda s: [{"sha": short(c), "subject": subjects[c], "concern": c in concern} for c in s]
    if tangle:
        out = {"status": "entangled", **{k: short(v) if isinstance(v, str) else v for k, v in tangle.items()},
               "order": entries(seq)}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 2

    seq, first, end, stop = advance(replay, seq, first, end)
    head_tree = git("rev-parse", a.head + "^{tree}").stdout.strip()
    if replay.apply(seq)[0] != head_tree:
        sys.exit("Replayed tree differs from {}; the reorder changed content.".format(a.head))
    result = commit_chain(replay, a.base, seq)
    out = {"status": "gathered", "result": result,
           "order": entries(seq),
           "block": [short(seq[first]), short(seq[end - 1])],
           "advance_blocked_by": short(stop) if stop else None}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
