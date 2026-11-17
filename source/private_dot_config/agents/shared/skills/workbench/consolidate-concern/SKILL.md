---
name: consolidate-concern
description: >
  Gather one concern of a commit range into a contiguous, squashed block placed as early as it can go, folding regressions into the commits that introduced them.
disable-model-invocation: true
---

Reduce the noise in `<base>..HEAD` on the current branch for one concern. Its commits are gathered into a contiguous block placed as early in the range as it can go, then squashed, so a regression lands with its fix and repeated versions, experiments and reversals collapse. One run consolidates one concern; run again on the remainder for the next.

The user is the authority on intent; evidence informs the conversation and settles questions of fact. Splitting, reordering and squashing never change the final tree: `git diff <orig> HEAD` is empty after every step that rewrites history.

`<slug>` is the branch name with `/` replaced by `-`.

## Preconditions

- The working tree is clean.
- A check command runs in this worktree: the build and the tests for the layers the range touches. Prepare missing dependencies with [git-worktrees](../../git-worktrees/SKILL.md). If the check cannot run, stop, unless the user explicitly accepts a weaker one.
- Run `git backup` and record the branch it prints as `<orig>`. The run rewrites the current branch; `<orig>` is the recovery point and the tree to match. Run every rebase with `--no-update-refs`; otherwise `rebase.updateRefs` moves `<orig>` along with the rewrite.

## 1. Intent

Orient cheaply: `git log --format='%h %s' <base>..HEAD`, `git diff --stat <base> HEAD` (`--dirstat=files` past about 100 paths), and a commit body when its subject suggests the reasoning is there. For deliberation, run `python3 scripts/sessions.py list <branch> <first commit author date> --cwd <worktree>`. When it returns sessions, digest them before posting the hypothesis: write `git diff --name-only <base> HEAD` to `.notes/<slug>/paths.txt` and dispatch one sub-agent per batch of about 150 KB of transcript with [references/session-digest-brief.md](references/session-digest-brief.md). The hypothesis's intent cites that deliberation, not commit subjects. Settle narrower questions with the `search`, `transcript --turns` and `events` subcommands (`--help`). Never read a transcript whole or an unqualified diff of the range.

Post a hypothesis of the prevailing concern — statement, intent and boundary, with the evidence for each — and settle it in [brainstorming](../../brainstorming/SKILL.md) rounds. Every later decision is measured against the settled boundary.

## 2. Classify

Dispatch sub-agents with [references/classify-brief.md](references/classify-brief.md), each with a batch of about 20 commits, fewer when diffs are large. Each commit comes back `in`, `out` or `mixed`, with the in-concern parts of a mixed commit. Take uncertain verdicts to the user with a recommendation.

## 3. Split

In one `git rebase -i <base>` walk, stop at each mixed commit and split it into its concern part followed by the remainder (`git reset HEAD^`, then stage by path, `git add -p`, or a line-level patch through `git apply --cached`). Each part keeps the original message, trimmed to its content.

## 4. Gather

Let `F` be the first concern commit. Move each later concern commit `C` back to the end of the block one adjacent swap at a time, so a conflict names the commit `N` that blocks it. On a conflict, `git rebase --abort`, and move `N` to before `F` instead, again one swap at a time. If that also conflicts, `N` is entangled with the block: split off its concern part, or absorb it into the concern when the settled intent covers it. Ask the user only when the intent does not decide.

## 5. Advance

Move the block earlier past each commit before it, one swap at a time, until a swap conflicts or the block reaches `<base>`.

## 6. Squash

Squash within the block as far as meaning allows. Commits that carry one meaning become one commit; a split stays where squashing would conflate meanings or make a commit unnecessarily large. Do not hunt for fixes, reversals or experiments; they fold in with the change they correct. Write the messages from the settled intent, following [commit](../../writing/commit/SKILL.md). A later run moves this block only as a whole.

## 7. Verify

1. `git diff <orig> HEAD` is empty.
2. `git rebase --exec '<check>' <base>` passes. A failure is a dependency no conflict revealed: bisect it to the move that separated the commits and resolve it as in step 4.
3. Dispatch one sub-agent with [references/history-review-brief.md](references/history-review-brief.md). Fix each item it reports and re-run it until it reports nothing.

Report the block's commits and `<orig>`. Leave `<orig>` in place.
