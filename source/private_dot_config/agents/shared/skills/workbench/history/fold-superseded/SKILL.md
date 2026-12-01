---
name: fold-superseded
description: >
  Fold work a commit range itself overtook into the commit it overtook: reversed decisions, corrected mistakes, abandoned experiments, and additions that complete an earlier commit.
disable-model-invocation: true
---

Rewrite `<base>..HEAD` so that a change the range later reversed, corrected or completed appears once, in its final form, in the commit that introduced it. Work one pair at a time: a later commit, and the earlier commit in the range that owns what it changes.

Apply **Evidence**, **Session lookup** and **Rewriting** from [conventions](../conventions.md). When the conversation holds a brief, its aim is further evidence for a verdict; the skill runs without one.

## 1. Drop what left no trace

Run `python3 ../scripts/prune.py <base>` (`--help`). It drops commits whose removal leaves the head tree unchanged and strips paths created and deleted within the range. Adopt its result and reword each commit it reports as shrunk.

## 2. Find pairs

- **Erased lines.** `python3 ../scripts/superseded.py <base>` (`--help`) lists each pair where the later commit takes away lines the earlier one added.
- **Completions.** An inventory entry whose `adds to` names an earlier commit is a candidate. Use the inventory in this conversation, or follow [inventory-commits](../inventory-commits/SKILL.md) when the user wants completions found.
- **A commit the user names.** Find its owner from its diff with `git log --oneline <base>..<commit>^ -S'<symbol>'` or `-- <path>`.

A commit whose owner predates `<base>` is a change in its own right. Leave it as it is.

## 3. Decide each pair

A fold applies whatever the size of either commit and whatever its relation to an aim.

| The later commit | Fold when | Keep separate when |
| --- | --- | --- |
| Only removes the earlier lines (`replaced` is 0) | Always: the earlier state was abandoned | — |
| Replaces the earlier lines | The earlier state was a mistake or a decision since reversed | It is a next step, and the earlier commit's effect still holds at the head |
| Adds to what the earlier commit introduced | The earlier commit needed the addition to be right | The addition gives the thing a new capability |

Fold the first row without asking. When the removed lines reappear elsewhere in the same later commit, that commit moved them: judge it by the second row, and keep the removal and the addition together. For the other rows, fold or keep without asking when the evidence settles it, and report the verdict. Bring the pair to the user with a recommendation when the verdict turns on intent.

## 4. Fold

1. When the later commit holds anything besides the change being folded (`whole_commit` is false), split that change into its own commit first.
2. Run `python3 ../scripts/fold.py <base> <owner> <commit>` (`--help`) and adopt `result`.
3. On `entangled`, a commit between the two builds on the lines being moved. That is evidence the earlier state was a step. Bring the pair and the reported paths to the user.
4. Rerun step 2's script before the next pair: the fold changed the later shas.

Stop when every remaining pair is kept by a verdict from step 3. Report the folds made, each pair kept with its reason, the verdicts the user decided, and `<orig>`.
