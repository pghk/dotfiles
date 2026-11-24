---
name: consolidate-concern
description: >
  Gather one concern of a commit range into a contiguous, squashed block placed as early as it can go, folding regressions into the commits that introduced them.
disable-model-invocation: true
---

Reduce the noise in `<base>..HEAD` on the current branch for one concern. Its commits are gathered into a contiguous block placed as early in the range as it can go, then squashed, so a regression lands with its fix and repeated versions, experiments and reversals collapse. One run consolidates one concern; run again on the remainder for the next.

The user is the authority on intent; evidence informs the conversation and settles questions of fact. Pruning, splitting, reordering and squashing never change the final tree: `git diff <orig> HEAD` is empty after every step that rewrites history.

`<slug>` is the branch name with `/` replaced by `-`.

## Preconditions

- The working tree is clean.
- The range's tests pass at HEAD in this worktree. Run them before step 1. If they cannot run or fail, stop, unless the user explicitly accepts weaker evidence.
- Run `git backup` and record the branch it prints as `<orig>`. The run rewrites the current branch; `<orig>` is the recovery point and the tree to match. Run every rebase with `--no-update-refs`; otherwise `rebase.updateRefs` moves `<orig>` along with the rewrite.

## 1. Intent

Orient cheaply: `git log --format='%h %s' <base>..HEAD`, `git diff --stat <base> HEAD` (`--dirstat=files` past about 100 paths), and a commit body when its subject suggests the reasoning is there. For deliberation, load [session-discovery](../../session-discovery/SKILL.md) and find candidate sessions across supported sources using the branch, worktree, first commit author date, changed paths and subject terms. Metadata narrows candidates; incomplete metadata calls for broader content search. Digest relevant sessions before posting the hypothesis: write `git diff --name-only <base> HEAD` to the session folder's `files/paths.txt` and dispatch one sub-agent per batch of about 150 KB of relevant conversation with [references/session-digest-brief.md](references/session-digest-brief.md). Pass source-qualified session references and bounded reading scopes, splitting large sessions by question or window. The hypothesis's intent cites that deliberation, not commit subjects. Settle narrower questions through the source's search and window-reading methods. Never read a transcript whole or an unqualified diff of the range.

Post a hypothesis of the prevailing concern — statement, intent and boundary, with the evidence for each — and settle it in [brainstorming](../../brainstorming/SKILL.md) rounds. The boundary names the changes the concern covers, never commits. Do not assign a fix in the hypothesis or treat fixes as a concern of their own; step 3 places each with the commit that introduced its bug. Every later decision is measured against the settled boundary.

## 2. Prune

Run `python3 scripts/prune.py <base>` (`--help`). It drops commits whose removal leaves the head tree unchanged, and strips paths created and deleted within the range. Adopt its result with `git reset --keep <result>`, and reword each commit it reports as shrunk to match its remaining content.

## 3. Classify

Dispatch sub-agents with [references/classify-brief.md](references/classify-brief.md), each with a batch of about 20 commits, fewer when diffs are large. Each commit comes back `in`, `out` or `mixed`, with the in-concern parts of a mixed commit. Take uncertain verdicts to the user with a recommendation.

## 4. Split

In one `git rebase -i <base>` walk, stop at each mixed commit and split it into its concern part followed by the remainder (`git reset HEAD^`, then stage by path, `git add -p`, or a line-level patch through `git apply --cached`). Each part keeps the original message, trimmed to its content.

## 5. Gather and advance

Run `python3 scripts/gather.py <base> <concern-sha>...` (`--help`). It reorders in memory, one adjacent swap at a time: each later concern commit moves back to the end of the block, a commit that blocks it moves to before the block, and the block then moves earlier until a swap conflicts. On `gathered`, adopt the result with `git reset --keep <result>`. On `entangled`, split off the reported commit's concern part, or absorb it into the concern when the settled intent covers it, then rerun. Ask the user only when the intent does not decide.

## 6. Squash

Squash within the block until another merge would make a subject join two effects or make a commit unnecessarily large. Do not hunt for fixes, reversals or experiments; they fold in with the change they correct. Write the messages from the settled intent, following [commit](../../writing/commit/SKILL.md). Report narrower concerns whose commits stay interleaved as candidates for a run with the block as the range.

## 7. Verify

1. `git diff <orig> HEAD` is empty.
2. Dispatch one sub-agent with [references/history-review-brief.md](references/history-review-brief.md). Fix each item it reports and re-run it until it reports nothing.

Report the block's commits and `<orig>`. Leave `<orig>` in place.
