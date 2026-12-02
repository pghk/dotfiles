# History work

Skills for reshaping a branch's commits before review. Each one produces a single outcome and can be run on its own, repeated on the same range with different inputs, or handed to a separate context. The user picks the outcome they want; a skill follows another only to get an input it lacks.

## Processes

| Skill | Outcome | Rewrites | Needs the brief |
| --- | --- | --- | --- |
| [prepare-for-pr](prepare-for-pr/SKILL.md) | End-to-end PR or stacked-PR prep composing the skills below through user checkpoints | Yes | Builds and uses it |
| [inventory-commits](inventory-commits/SKILL.md) | What each commit does, its size, and the earlier commit it adds to | No | No |
| [identify-aim](identify-aim/SKILL.md) | The brief: the range's aim, each commit's relation to it, and the boundaries the user settled | No | Produces it |
| [fold-superseded](fold-superseded/SKILL.md) | Reversed, corrected and completed work appears once, in the commit that introduced it | Yes | No |
| [group-commits](group-commits/SKILL.md) | Commits sharing a key sit together and are joined to the agreed granularity | Yes | For concern and feature keys |
| [rewriting-squashed-commits](../../writing/rewriting-squashed-commits/SKILL.md) | Each message states its commit's effect and a sourced reason | Messages only | Uses it when present |
| [review-history](review-history/SKILL.md) | A fresh-context report on the rewritten commits | No | Uses it when present |

[conventions.md](conventions.md) holds what they share: the kinds of evidence that decide a question, how sessions are consulted, the brief's format, and the rules every rewrite follows.

## Scripts

Each script reads a range and prints JSON. None touches the worktree or a ref; a rewriting script returns a commit to adopt.

| Script | Reports or produces |
| --- | --- |
| `scripts/superseded.py` | Pairs of commits where the later one takes away lines the earlier one added |
| `scripts/prune.py` | The range without commits and paths that leave no trace in the final tree |
| `scripts/fold.py` | The range with later commits joined to an earlier one |
| `scripts/gather.py` | The range with a set of commits moved into one early block |

Run their tests from this directory with `python3 -m unittest discover -s tests`.

## Neighboring work

Moving commits to another branch, rebasing onto a base that has moved, and deleting finished branches are separate tasks. Once a branch or stack is ready, [describe-changeset](../../writing/describe-changeset/SKILL.md) writes PR descriptions and [plan-qa](../../writing/plan-qa/SKILL.md) writes the QA plan.
