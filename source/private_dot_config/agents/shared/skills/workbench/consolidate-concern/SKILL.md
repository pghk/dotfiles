---
name: consolidate-concern
description: >
  Reshape a commit range so its main aim, agreed with the user, reads as one early block of reviewer-facing commits, folding corrections into the commits they correct.
disable-model-invocation: true
---

Reshape `<base>..HEAD` on the current branch so the range's main aim reads as a contiguous block of reviewer-facing commits, placed as early as it can go. A correction lands in the commit it corrects; repeated versions, experiments and reversals collapse. The branch carries all state: make each decision in git as soon as it is made, with no outline, map or plan, and keep every message true to its commit at every step.

The user is the authority on intent. Decide with three kinds of evidence only: what a change does, read from its diff; testimony, from the commit message, the session that made the change, or the user; and a reproduction, when causation is disputed. Blame and shared selectors or components only point where to look. Emoji, commit order, size and subject wording are not evidence of whether a change serves the aim.

No step changes the final tree: `git diff <orig> HEAD` is empty after every rewrite. Run every rebase with `--no-update-refs`; otherwise `rebase.updateRefs` moves `<orig>` along with the rewrite.

`<slug>` is the branch name with `/` replaced by `-`. The working tree must be clean.

## Sessions

Query sessions as questions arise, never by digesting them up front. Load [session-discovery](../../session-discovery/SKILL.md), search with the vocabulary of the change in question, and read bounded windows around the hits. Any session that touched the range may hold intent, including earlier consolidation or rebase sessions.

## 1. Inventory

Write `/tmp/consolidate-<slug>/inventory.md`: one line per commit stating what it changes and what it acts on, read from its diff, with the message as the author's claim. Dispatch sub-agents with [references/inventory-brief.md](references/inventory-brief.md), each with a batch of about 20 commits, fewer when diffs are large. The inventory is evidence, not a plan.

## 2. Back up, prune, fold corrections

Run `git backup` and record the branch it prints as `<orig>`, the recovery point and the tree to match.

Run `python3 ../history/scripts/prune.py <base>` (`--help`). It drops commits whose removal leaves the head tree unchanged and strips paths created and deleted within the range. Adopt its result with `git reset --keep <result>`, and reword each commit it reports as shrunk.

Fold each change that corrects something an earlier commit in the range broke into that commit, once testimony or a reproduction shows it: in `git rebase -i <target>^`, move it after its target as a `fixup`. When the move conflicts, abort it and bring the entanglement to the user. Folding does not depend on the aim, so continue it during step 3 as evidence arrives.

## 3. Agree the aim

This conversation is the main work. Open with a brief, informal guess that explains the inventory: "It looks like you reworked *mechanism* so that *problem* was solved, and extended it to *scope*; the rest looks like *what the remainder is*. Is that right?" Probe and refine over as many rounds as it takes: test each slot against inventory entries it does not explain, and query sessions to check a slot. The step ends when the user agrees the aim; every later decision is measured against it.

## 4. Shape the block

Relate each change to the aim: it implements the aim, extends it, corrects something it broke (fold it as in step 2), or is unrelated. A fix for a bug present at `<base>` is unrelated unless its effect serves the aim.

- Split a commit whose changes have different relations: in one `git rebase -i <base>` stop, `git reset HEAD^`, then commit each part (stage by path, `git add -p`, or a line-level patch through `git apply --cached`).
- Gather the block with `python3 ../history/scripts/gather.py <base> <block-sha>...` (`--help`) and adopt `gathered` with `git reset --keep <result>`. On `entangled`, split off the reported commit's part that serves the aim, or absorb it when the aim covers it, then rerun.
- Join commits that serve one effect until another merge would make a subject join two effects.

Make each move as it is decided, then rewrite the message of every commit it changed, following [commit](../../writing/commit/SKILL.md). Make a move without asking when the evidence settles it, and report it. Bring a move to the user with a recommendation when the evidence leaves it open or it turns on intent.

## 5. Verify and report

1. `git diff <orig> HEAD` is empty.
2. Dispatch one sub-agent with [references/history-review-brief.md](references/history-review-brief.md). Fix each item it reports and rerun it until it reports nothing.

Report the block's commits, `<orig>`, the moves the user decided, and any narrower concern whose commits stay interleaved. Leave `<orig>` in place.
