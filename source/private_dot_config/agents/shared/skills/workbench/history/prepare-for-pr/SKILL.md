---
name: prepare-for-pr
description: >
  Prepare a branch for a PR or stacked PRs: establish the aim, plan PR splits, consolidate and reorder commits, finalize commit messages, review history, and mark PR branches. Not for pushing or opening PRs.
---

Prepare `<base>..HEAD` for publication as one PR or a stack of PRs by sequencing the atomic skills in this directory through user checkpoints. Each step delegates its mechanics to the linked skill; follow [conventions](../conventions.md) throughout. Nothing is pushed.

## 1. Establish the range and brief

Find `<base>` against the current trunk ref (`origin/develop` or the repo's target base, not a stale local branch) and run [identify-aim](../identify-aim/SKILL.md) (which runs [inventory-commits](../inventory-commits/SKILL.md) when no inventory is in chat).

Done when the brief holds the agreed aim, a relation for every commit in `<base>..HEAD`, and any initial boundaries the user stated.

## 2. Plan PR bands and scope cuts

Propose whether the range ships as one PR or a stack of bands, using the brief's relations and any razor the user cares about (effect scope, layer, reviewable size, mechanical-first). For each proposed band, report commit count, net diffstat, and any cross-band file or test dependencies. Flag temporary plans, scratch artifacts, or unrelated commits to drop or keep.

Wait for the user to confirm the bands, branch naming, and any paths to drop, then record those decisions as settled boundaries in the brief.

## 3. Consolidate, drop, and reorder

Pin `<orig>` and identify the refs that should follow the rewrite per [conventions](../conventions.md#rewriting).

- Run [fold-superseded](../fold-superseded/SKILL.md) to find prunable paths, superseded pairs, and completions.
- Apply [group-commits](../group-commits/SKILL.md) within a band when joining small adjacent commits helps review.
- Present the proposed folds, drops, and final band order to the user before rewriting.

After confirmation, execute one rewrite at a time, preserving `entangled` boundaries unless the user approves joining them. After every step, verify `git diff <orig> HEAD` is empty (or differs only by paths the user explicitly approved dropping).

## 4. Finalize commit messages

Confirm the subject prefix (ticket key replacing gitmoji, preserving any commit that already carries another ticket's key, or keeping gitmoji). Follow [rewriting-squashed-commits](../../../writing/rewriting-squashed-commits/SKILL.md) and [commit](../../../writing/commit/SKILL.md) to re-derive messages for modified commits from their final diffs, verify cited hashes, wrap every message, and apply in one `bulk-reword.sh` pass.

## 5. Review history

Run [review-history](../review-history/SKILL.md) in a fresh context over all commits in the range with the settled brief. Fix verified gaps and re-run `review-history` on only the commits changed since the previous pass until no gaps remain.

## 6. Mark PR branches and verify

For a stacked PR, check each branch against its band's final tip. Create missing branches and align any refs that did not land on the agreed tips. Verify:

- each tip descends from the previous (`git merge-base --is-ancestor`);
- `git diff <orig> HEAD` matches the agreed final tree (empty outside approved drops);
- the working tree is clean (`git status --porcelain` is empty).

Report the branch tips, commit counts, net diffstats, folds applied, sets left unjoined, review outcome, and `<orig>`. Writing PR descriptions ([describe-changeset](../../../writing/describe-changeset/SKILL.md)) and QA plans ([plan-qa](../../../writing/plan-qa/SKILL.md)) are separate follow-on steps if requested.
