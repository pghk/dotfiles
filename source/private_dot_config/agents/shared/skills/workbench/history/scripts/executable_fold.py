#!/usr/bin/env python3
"""Fold later commits into an earlier commit of the same range.

Usage: fold.py <base> <owner> <commit>... [--squash] [--head REF]

Replays <base>..<head> (default HEAD) in memory with `git merge-tree`,
touching neither the worktree nor any ref. Each <commit> moves back to
directly after <owner>, one adjacent swap at a time, and joins it. The
joined commit keeps <owner>'s author and message; --squash appends the
folded commits' messages to it. An owner whose change the fold cancels
is dropped.

Prints JSON on stdout:

  {"status": "folded", "result": <sha>, "owner": <sha|null>}
      The rewritten history is <result>, a commit chain on <base> with
      the same final tree as <head>. Adopt it with
      `git reset --keep <result>`. <owner> is the joined commit, or
      null when it was dropped.

  {"status": "entangled", "commit": <sha>, "conflicts_with": <sha>,
   "paths": [...]}
      <commit> cannot reach <owner>: moving it before conflicts_with
      conflicted on paths, so conflicts_with builds on what <commit>
      changes or the reverse.

Exit status: 0 folded, 2 entangled, 1 usage or repository error.
"""
import argparse
import json
import sys

from gather import Replay, git, move, recommit


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("owner")
    p.add_argument("commit", nargs="+")
    p.add_argument("--squash", action="store_true")
    p.add_argument("--head", default="HEAD")
    a = p.parse_args()

    rng = a.base + ".." + a.head
    if git("rev-list", "--count", "--merges", rng).stdout.strip() != "0":
        sys.exit("Expected a linear range, got merge commits in {}.".format(rng))
    seq = git("rev-list", "--reverse", rng).stdout.split()

    def resolve(name):
        full = git("rev-parse", "--verify", name + "^{commit}").stdout.strip()
        if full not in seq:
            sys.exit("Expected a commit in {}, got {}.".format(rng, name))
        return full

    owner = resolve(a.owner)
    at = seq.index(owner)
    folded = sorted({resolve(c) for c in a.commit}, key=seq.index)
    if seq.index(folded[0]) <= at:
        sys.exit("Expected commits later than the owner {}, got {}.".format(a.owner, folded[0][:10]))

    replay = Replay(a.base)
    for offset, commit in enumerate(folded, start=1):
        moved, err = move(replay, seq, seq.index(commit), at + offset)
        if not moved:
            print(json.dumps({"status": "entangled", "commit": commit[:10], "conflicts_with": err[0][:10],
                              "paths": err[1]}, indent=2, ensure_ascii=False))
            return 2
        seq = moved
    end = at + 1 + len(folded)

    if replay.apply(seq)[0] != git("rev-parse", a.head + "^{tree}").stdout.strip():
        sys.exit("Replayed tree differs from {}; the fold changed content.".format(a.head))
    message = None
    if a.squash:
        message = "\n\n".join(git("log", "-1", "--format=%B", c).stdout.strip() for c in seq[at:end]) + "\n"
    cancelled = replay.apply(seq[:at])[0] == replay.apply(seq[:end])[0]

    parent = git("rev-parse", a.base + "^{commit}").stdout.strip()
    joined = None
    for i, commit in enumerate(seq):
        if i == at and not cancelled:
            parent = joined = recommit(owner, replay.apply(seq[:end])[0], parent, message)
        elif not at <= i < end:
            parent = recommit(commit, replay.apply(seq[:i + 1])[0], parent)
    print(json.dumps({"status": "folded", "result": parent, "owner": joined and joined[:10]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
