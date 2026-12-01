#!/usr/bin/env python3
"""List the lines a range adds that a later commit in the range takes away.

Usage: superseded.py <base> [--head REF]

Reads <base>..<head> (default HEAD) and changes nothing. For every line a
commit deletes, it finds the commit that added the line. When that commit
is also in the range, the line is absent from a squash of the range, and
the two commits form a pair.

Prints JSON on stdout:

  {"pairs": [{"superseded": {"sha", "subject"}, "by": {"sha", "subject"},
              "removed": <lines>, "replaced": <lines>, "paths": [...],
              "whole_commit": <bool>}]}
      superseded    the earlier commit, whose lines are gone.
      by            the later commit, which took them away.
      removed       lines deleted with nothing put in their place.
      replaced      lines deleted in a hunk that also adds lines.
      whole_commit  true when `by` changes nothing except lines that
                    `superseded` added, so it can fold into it unsplit.

Pairs are ordered by `by`, then by `superseded`, oldest first. A line that
predates <base> forms no pair. Lines are matched by position, so content
moved to another place counts as removed where it was.

Exit status: 0 on success, 1 on usage or repository error.
"""
import argparse
import json
import re
import subprocess
import sys

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@", re.M)
BLAME_ENTRY = re.compile(r"^([0-9a-f]{40}) \d+ (\d+) (\d+)$", re.M)


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("git {} failed: {}".format(" ".join(args), r.stderr.strip()))
    return r.stdout


def changed_files(commit):
    """Yield (status, path before, path after) for each file the commit changes."""
    fields = git("diff-tree", "-r", "-M", "--no-commit-id", "--name-status", "-z", commit).split("\0")
    i = 0
    while i < len(fields) - 1:
        status = fields[i][0]
        if status in "RC":
            yield status, fields[i + 1], fields[i + 2]
            i += 3
        else:
            yield status, fields[i + 1], fields[i + 1]
            i += 2


def deletions(commit, before, after):
    """Return [(first deleted line, deleted count, added count)] for one file."""
    patch = git("diff", "-U0", "-M", commit + "^", commit, "--", before, after)
    count = lambda text: 1 if text is None else int(text)
    return [(int(m[1]), count(m[2]), count(m[3])) for m in HUNK.finditer(patch)]


def authors(base, commit, path, spans):
    """Map each line number in spans to the commit that added it, as of commit's parent."""
    ranges = [arg for start, n in spans for arg in ("-L", "{},+{}".format(start, n))]
    out = git("blame", "--incremental", *ranges, base + ".." + commit + "^", "--", path)
    return {line: m[1] for m in BLAME_ENTRY.finditer(out)
            for line in range(int(m[2]), int(m[2]) + int(m[3]))}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("--head", default="HEAD")
    a = p.parse_args()

    rng = a.base + ".." + a.head
    if git("rev-list", "--count", "--merges", rng).strip() != "0":
        sys.exit("Expected a linear range, got merge commits in {}.".format(rng))
    seq = git("rev-list", "--reverse", rng).split()
    in_range = set(seq)
    describe = lambda c: {"sha": c[:10], "subject": git("log", "-1", "--format=%s", c).strip()}

    pairs = []
    for commit in seq[1:]:
        found = {}
        deleted_from = set()
        changes_more = False
        for status, before, after in changed_files(commit):
            hunks = deletions(commit, before, after) if status != "A" else []
            spans = [(start, n) for start, n, _ in hunks if n]
            if len(spans) < len(hunks) or not hunks:
                changes_more = True
            if not spans:
                continue
            author = authors(a.base, commit, before, spans)
            for start, n, added in hunks:
                for line in range(start, start + n):
                    owner = author[line] if author[line] in in_range else None
                    deleted_from.add(owner)
                    if owner:
                        pair = found.setdefault(owner, {"removed": 0, "replaced": 0, "paths": set()})
                        pair["replaced" if added else "removed"] += 1
                        pair["paths"].add(before)
        for owner in sorted(found, key=seq.index):
            pairs.append({"superseded": describe(owner), "by": describe(commit),
                          "removed": found[owner]["removed"], "replaced": found[owner]["replaced"],
                          "paths": sorted(found[owner]["paths"]),
                          "whole_commit": not changes_more and deleted_from == {owner}})
    print(json.dumps({"pairs": pairs}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
