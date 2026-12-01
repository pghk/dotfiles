---
name: group-commits
description: >
  Reorder and join the commits of a range by one key (concern, feature, path or file set) at a granularity agreed with the user.
disable-model-invocation: true
---

Rewrite `<base>..HEAD` so commits that share a key sit together, and join the ones the granularity policy says a reader does not need apart. Commits are written for someone reading the history later to learn why the code is as it is.

Apply **Rewriting** from [conventions](../conventions.md).

## 1. Choose the key

- **Path or file set.** These need no brief. `GIT_EDITOR=true git -c rebase.updateRefs=false path-squash <path> <base>` squashes commits that change only files within `<path>`. `GIT_EDITOR=true git -c rebase.updateRefs=false smart-squash <base>` squashes commits that change exactly the same set of files. Skip to step 4 after either.
- **Concern or feature.** These need the brief described in [conventions](../conventions.md). When the conversation holds none for this range, follow [identify-aim](../identify-aim/SKILL.md) first.

## 2. Decide the grouping

Apply this policy to each commit's relation in the brief and its size in the inventory:

| Relation to the aim | Small | Large |
| --- | --- | --- |
| Constituent | Stays separate | Stays separate |
| Adjacent | Joins the other small adjacent commits | Stays separate |
| Unrelated | Untouched | Untouched |

Say which size you treated as small. Post the grouping as a list: the constituent block in order, each set of adjacent commits to join, and the commits left alone. A settled boundary in the brief overrides the policy. Rewrite after the user confirms the list.

## 3. Rewrite

- **Gather the constituents.** `python3 ../scripts/gather.py <base> <constituent-sha>...` (`--help`) moves them into one block, as early as it can go. Adopt `result`.
- **Join a set.** `python3 ../scripts/fold.py <base> <first> <rest>... --squash` (`--help`) joins the set into its first commit and keeps every message as evidence for the rewritten one. Adopt `result`.

On `entangled`, the reported commits change the same lines. Ask the user whether those changes belong together, giving the two commits and the paths. Join them when the user says they do; otherwise leave the set unjoined and record the answer as a settled boundary.

## 4. Finish

Rewrite the message of each joined commit. Report the resulting order, the sets joined, the answers the user gave, any set left unjoined, and `<orig>`.
