# Conventions for history work

Shared by the skills in this directory. Read the sections the calling skill names.

## Evidence

The user is the authority on intent. Three kinds of evidence decide a question:

- **The diff** shows what a change does.
- **Testimony** gives the reason: the commit message, the session that made the change, or the user.
- **A reproduction** settles disputed causation.

Blame, shared paths, shared selectors and the output of `superseded.py` only point where to look. Emoji, commit order and subject wording are not evidence of purpose.

## Session lookup

Look sessions up one question at a time, when a specific question about a change arises. Dispatch a sub-agent with the question, the repository, the commits or symbols involved, the active session ID or date to exclude, and the path of [session-discovery](../../session-discovery/SKILL.md). Require it to check every available harness source before reporting that the sessions do not say. It returns the answer with the quoted evidence and its session reference. Any earlier session that touched the range may hold the reason, including earlier rewrite sessions.

## The brief

The brief carries what [identify-aim](identify-aim/SKILL.md) settled to the processes that use it. It lives in the conversation: paste it into a sub-agent's prompt, and write it to no file.

- **Aim.** One or two sentences: the mechanism that changed, the problem that solved, and the scope it reached.
- **Relations.** One line per commit: short sha, subject, and its relation to the aim.
  - *Constituent*: it implements the aim or extends it to the stated scope.
  - *Adjacent*: it supports the aim's work or follows from it, and the aim would be complete without it.
  - *Unrelated*: neither. A fix for a bug present at `<base>` is unrelated unless its effect serves the aim.
- **Settled boundaries.** Each grouping or separation the user decided, with the reason. A later process treats these as closed.

A rewrite changes the sha of every commit after the one it touched. Resolve a brief entry by its subject when its sha is no longer in the range.

## Rewriting

These hold for every process that rewrites a range.

1. Start from a clean working tree. Record the original tip as `<orig>` with `orig=$(git rev-parse HEAD)` and pin it with `git update-ref "refs/rewrites/$orig" "$orig"`. Leave this recovery ref in place; rebase updates branch refs, not recovery refs.
2. Identify which branch refs should follow the rewrite. Inherit Git's ref-update configuration; agree on exceptions before rebasing. Make one rewrite at a time. Adopt a script's `result` with `git reset --keep <result>`. Run rebases as `GIT_EDITOR=true git -c rerere.enabled=false rebase ...` to prevent reuse of stale conflict resolutions.
3. After every rewrite, verify the expected branch tips and that `git diff <orig> HEAD` prints nothing. When it prints a difference, return to the last state that matched before doing anything else.
4. Reword each commit whose content changed so its message is true of its diff, following [rewriting-squashed-commits](../../writing/rewriting-squashed-commits/SKILL.md).

Split a commit in one rebase stop: mark it `edit` in `git rebase -i <commit>^`, run `git reset HEAD^`, then commit each part. Stage a part by path, or by a line-level patch through `git apply --cached`. The part that keeps the original purpose keeps the original message (`git commit -C <commit>`).
