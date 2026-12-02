#!/bin/bash
# Reword every commit in <base>..HEAD using pre-written message files.
#
# Usage:
#   bulk-reword.sh <base-commit> <messages-dir>
#
# <messages-dir> must contain exactly one message file per commit in the
# range, named so that a plain `ls` sorts them oldest-commit-first (e.g.
# 01.txt, 02.txt, ...). `git log --reverse --format='%H %s' <base>..HEAD`
# gives that order. Each file's first line is the subject; the rest is
# the body (run them through wrap-commit-message.py first — see the
# commit skill).
#
# Runs the rebase with rebase.updateRefs and rerere disabled, checks for
# `#`-leading lines before starting, and verifies commit count, 1:1
# ordered diffstats, and identical final tree after the rebase.

set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "usage: bulk-reword.sh <base-commit> <messages-dir>" >&2
  exit 1
fi

base="$1"
msgdir="$2"
skill_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -d "$msgdir" ]; then
  echo "bulk-reword: $msgdir is not a directory" >&2
  exit 1
fi

n_commits="$(git rev-list --count "$base"..HEAD)"
n_files="$(find "$msgdir" -maxdepth 1 -type f | wc -l | tr -d ' ')"
if [ "$n_commits" != "$n_files" ]; then
  echo "bulk-reword: $n_commits commits in range but $n_files files in $msgdir — aborting" >&2
  exit 1
fi

# Reject `#`-leading lines before starting: rebase reword uses strip cleanup
# and would silently delete them.
bad_hash=0
while IFS= read -r -d '' msgfile; do
  if grep -n '^#' "$msgfile" >&2; then
    echo "bulk-reword: $msgfile has a #-leading line (rebase strip cleanup drops these) — aborting" >&2
    bad_hash=1
  fi
done < <(find "$msgdir" -maxdepth 1 -type f -print0 | sort -z)
if [ "$bad_hash" -ne 0 ]; then
  exit 1
fi

pre_head="$(git rev-parse HEAD)"
pre_tree="$(git rev-parse 'HEAD^{tree}')"

BULK_REWORD_COUNTER="$(mktemp)"
pre_stats="$(mktemp)"
post_stats="$(mktemp)"
trap 'rm -f "$BULK_REWORD_COUNTER" "$pre_stats" "$post_stats"' EXIT

dump_ordered_stats() {
  local out="$1"
  local i=0
  local sha
  : > "$out"
  while IFS= read -r sha; do
    i=$((i + 1))
    printf '=== %03d ===\n' "$i" >> "$out"
    git show --stat --format='' "$sha" >> "$out"
  done < <(git rev-list --reverse "$base"..HEAD)
}

dump_ordered_stats "$pre_stats"

export BULK_REWORD_MSGDIR="$msgdir"
export BULK_REWORD_COUNTER
echo 0 > "$BULK_REWORD_COUNTER"

GIT_SEQUENCE_EDITOR="python3 $skill_dir/mark-all-reword.py" \
GIT_EDITOR="python3 $skill_dir/apply-next-message.py" \
  git -c rebase.updateRefs=false -c rerere.enabled=false rebase -i "$base"

post_commits="$(git rev-list --count "$base"..HEAD)"
post_tree="$(git rev-parse 'HEAD^{tree}')"
dump_ordered_stats "$post_stats"

failed=0
if [ "$post_commits" != "$n_commits" ]; then
  echo "bulk-reword: commit count changed ($n_commits -> $post_commits); pre-reword HEAD was $pre_head" >&2
  failed=1
fi
if [ "$post_tree" != "$pre_tree" ]; then
  echo "bulk-reword: tree changed ($pre_tree -> $post_tree); pre-reword HEAD was $pre_head" >&2
  failed=1
fi
if ! diff -u "$pre_stats" "$post_stats" >&2; then
  echo "bulk-reword: ordered diffstats diverged; pre-reword HEAD was $pre_head" >&2
  failed=1
fi
if [ "$failed" -ne 0 ]; then
  exit 1
fi

echo "bulk-reword: verified $post_commits commits (1:1 diffstats, identical tree ${post_tree:0:12})"
