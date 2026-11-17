#!/usr/bin/env python3
"""Remove the changes in a range that never reach its head.

Usage: prune.py <base> [--head REF]

Rewrites <base>..<head> (default HEAD) in memory, touching neither the
worktree nor any ref:

  Strip  A path absent at both <base> and <head> is removed from every
         commit, unless a commit renames it. A commit left empty is
         dropped.
  Drop   A commit whose removal leaves the head tree unchanged is
         dropped. Drops accumulate in order, each tested with the
         earlier ones applied.

Prints JSON on stdout:

  {"result": <sha>, "stripped_paths": [...],
   "dropped": [{"sha", "subject", "reason": "emptied" | "superseded"}],
   "shrunk": [{"sha", "subject"}]}
      <result> is a commit chain on <base> with the original authors
      and messages and the same final tree as <head>; it is <head>
      itself when nothing was pruned. Adopt it with
      `git reset --keep <result>`. A shrunk commit kept its message but
      lost stripped paths; reword it to match its remaining content.

Exit status: 0 on success, 1 on usage or repository error.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from gather import Replay, git, recommit


def paths(tree):
    return set(git("ls-tree", "-r", "--name-only", tree).stdout.splitlines())


def strip(base, seq, doomed):
    """Return [(original, new commit or None if emptied)] with doomed paths removed."""
    parent = git("rev-parse", base + "^{commit}").stdout.strip()
    parent_tree = git("rev-parse", parent + "^{tree}").stdout.strip()
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        run = lambda *a: subprocess.run(["git", *a], env=env, check=True, capture_output=True,
                                        text=True).stdout.strip()
        for c in seq:
            run("read-tree", c)
            if doomed:
                run("rm", "--cached", "-q", "--ignore-unmatch", "--", *sorted(doomed))
            tree = run("write-tree")
            if tree == parent_tree:
                out.append((c, None))
                continue
            parent, parent_tree = recommit(c, tree, parent), tree
            out.append((c, parent))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("--head", default="HEAD")
    a = p.parse_args()

    rng = a.base + ".." + a.head
    if git("rev-list", "--count", "--merges", rng).stdout.strip() != "0":
        sys.exit("Expected a linear range, got merge commits in {}.".format(rng))
    seq = git("rev-list", "--reverse", rng).stdout.split()
    head = git("rev-parse", a.head + "^{commit}").stdout.strip()
    head_tree = git("rev-parse", head + "^{tree}").stdout.strip()
    subject = lambda c: git("log", "-1", "--format=%s", c).stdout.strip()

    touched, renamed, touches = set(), set(), {}
    for c in seq:
        for line in git("diff-tree", "-r", "-M", "--no-commit-id", "--name-status", c).stdout.splitlines():
            status, *names = line.split("\t")
            touched.update(names)
            touches.setdefault(c, set()).update(names)
            if status.startswith("R"):
                renamed.add(names[0])
    doomed = touched - renamed - paths(a.base) - paths(head)

    dropped = []
    kept = []
    for orig, new in strip(a.base, seq, doomed):
        if new:
            kept.append((orig, new))
        else:
            dropped.append({"sha": orig[:10], "subject": subject(orig), "reason": "emptied"})

    replay = Replay(a.base)
    chain = [new for _, new in kept]
    for orig, new in kept:
        trial = [c for c in chain if c != new]
        if trial and replay.apply(trial)[0] == head_tree:
            chain = trial
            dropped.append({"sha": orig[:10], "subject": subject(orig), "reason": "superseded"})

    if replay.apply(chain)[0] != head_tree:
        sys.exit("Pruned tree differs from {}; nothing was adopted.".format(a.head))
    if dropped or doomed:
        parent = git("rev-parse", a.base + "^{commit}").stdout.strip()
        for i, c in enumerate(chain):
            parent = recommit(c, replay.apply(chain[:i + 1])[0], parent)
        result = parent
    else:
        result = head
    order = {orig[:10]: i for i, orig in enumerate(seq)}
    dropped.sort(key=lambda d: order[d["sha"]])
    gone = {d["sha"] for d in dropped}
    shrunk = [{"sha": c[:10], "subject": subject(c)} for c in seq
              if c[:10] not in gone and touches.get(c, set()) & doomed]
    print(json.dumps({"result": result, "stripped_paths": sorted(doomed), "dropped": dropped, "shrunk": shrunk},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
