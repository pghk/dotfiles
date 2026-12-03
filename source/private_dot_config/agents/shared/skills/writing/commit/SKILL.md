---
name: commit
description: >
  Commit message conventions and the mechanics of writing or rewriting them. Use when composing, rewording, squashing, or amending a message, including commits made on your own initiative.
---

Apply [Express Intent](../../principles/principle-express-intent/SKILL.md) when selecting the reasoning a message needs. The subject identifies the change for a reader scanning many commits: its kind and the area it touches. The body gives a self-contained explanation for someone examining the changed code: what effect the change has on the system and, when known, why it belongs there. Keep it brief and plain.

## Rules

**Subject line:**

- `<gitmoji> <imperative summary>`
- Capitalize first word after emoji
- Complete the sentence "If merged, this commit will..." with an imperative phrase
- Say what the change does, in the shape of its kind: a fix names the failure and triggering condition; a feature names the capability and intended use
- Name the purpose and affected area at the coarsest level that stays true. Put supporting detail in the body
- ≤50 chars when possible, hard cap 72
- No trailing period
- If the subject can't name the change without joining two effects, split the commit before writing the message

**Body (if needed):**

- Include when the change needs explanation beyond a brief summary; skip when it doesn't
- **Make the change the actor in the body's opening sentence.** Explain its concrete effect: what it enables, prevents, or changes
- Follow with details that explain how the effect is achieved. Include concrete diagnostics and implementation details where they support the explanation; leave inventories of edits and restatements of changed documentation or tests to the diff
- Include the motivating reason when supported by the request, accepted decisions, or recovered context. Distinguish that reason from consequences established by the implementation or observation. When motivation is unknown, describe the effect without supplying a benefit
- Describe undesired behavior in terms a reader would recognize. For a fix, add regression provenance when known, tied to what the fix addresses. Where a ticket or issue exists, carry only what a reader holding it still lacks
- State behaviour a reader would see change outside the subject's scope, keeping the change as the actor ("It also amends …"). If nothing observable changes elsewhere, say nothing
- Claim only the effect the change itself has. When the outcome depends on the caller, say what the change allows them to do
- Include at most one additional explanatory statement about the principle, constraint, or alternative that decides the approach. Name the means once and connect it to the property it provides
- Write for a reader who arrives later with no memory of the session. What you tried, verified, or ruled out, and corrections made during the work, do not appear
- Describe behaviour a reader can observe. Name a symbol when it's the only way to say which thing you mean
- Write plain sentences, one thought each, not semicolon chains. Make each pronoun point to one noun. Give each concept one name, using the codebase's names; do not invent terms
- Reference a prior commit by 7-char short hash, with a parenthetical qualifier where the reference needs a condition attached
- Wrap at 72 chars

**Example body:**

```text
This identifies Alpha routes with no gallery coverage record, helping
developers find screens that need captures before reviewing a UI change.
The check also flags stale route names and recognizes explicit
uncaptured entries.
```

**Check the draft:** Read the body's first sentence without the subject or later sentences; its concrete effect must be clear. For each claimed benefit, identify what changed, how that change produces the benefit, and what supports that connection. If the explanation also fits the unchanged behavior, make the claim more specific or remove it. Then read the whole body: distinguish behavior that motivates the change from behavior it establishes, retain details that support the explanation, and state every observable change outside the subject's scope.

**Auto-Clarity**

Always include body for: breaking changes, security fixes, data migrations, anything reverting a prior commit. Never compress these into subject-only — future debuggers need the context. This mandates a body's presence, not its length: a few lines carrying what changes and why meet the bar.

**Publication rewrites**

When preparing an unpublished feature branch for publication:

- Fold corrections to behavior introduced by the feature into the feature commit
- Keep fixes for problems that predate the feature as separate commits
- Drop temporary plans and execution-evidence commits unless they are explicitly part of the deliverable

When splitting or rewording commits, or after squash, fixup, or reorder, reread every surviving message against its final diff. Treat inherited explanations as claims to recheck, not evidence. Preserve supported reasons that still apply to the resulting commit; narrow or remove claims whose support is unavailable. Remove rationale about code the resulting commit does not contain, and any account of the development process.

**Multi-line commit invocation**

Write multi-line messages with `git commit -F - <<'EOF' ... EOF` (heredoc to stdin). Don't nest a heredoc inside `-m "$(cat <<'EOF' ...)"` — the extra layer of shell quoting breaks.

**Verify the staged state**

Commands such as `git cherry-pick -n`, `git merge --no-commit`, and `git apply --index` populate the index before later edits. Before committing, inspect both `git diff --cached` and `git diff` and confirm the selected content is the version that was verified. Finish discovery and validation before staging; keep staging, final inspection, and committing together.

For verified whole-file units, use `git commit --only -- <paths>` to select those paths' working-tree contents independently of other staged paths. Register new files with `git add -N -- <paths>` first. For hunk-selected units, stage the intended hunks and confirm the full index contains only that unit before committing without path arguments.

**Wrapping a drafted message**

`wrap-commit-message.py` in this skill directory wraps a subject+body to the width and length limits above and flags an over-length subject, without the pitfalls of general-purpose text tools: BSD `fmt -s` silently inserts a double space after every sentence, and `awk 'length'` (and similar byte-counting checks) overcounts a line the moment it has an em dash or other multibyte character, reporting a wrap violation that isn't real. Prefer it over hand-wrapping any time you're composing more than one message, or composing one with non-ASCII punctuation:

```bash
wrap-commit-message.py draft.txt                  # print wrapped, don't touch the file
wrap-commit-message.py --in-place draft.txt        # rewrap in place
printf '%s' "$msg" | wrap-commit-message.py         # via stdin
```

For rewriting an entire commit range at once (not just drafting one message), see the rewriting-squashed-commits skill.

**Resolving a commit to fix up**

`git log --grep=<subject>` also matches the `fixup!`/`squash!` commits created against that subject, so it returns the fixup rather than its target — `rebase --autosquash` then squashes nothing while still reporting success. `--invert-grep` inverts every `--grep` pattern given to it, so it cannot exclude fixups while matching a subject: combining the two selects a commit matching neither, and the fixup silently lands on whatever that is. Resolve the target hash and keep it before creating any fixup.

Nothing fails when a fixup lands on the wrong commit. The rebase reports success, the working tree ends up correct, and the tests still pass — the damage is visible only in the commits. Check each commit's diffstat afterwards to confirm every hunk sits where it belongs.

**Citing a commit**

A rewrite leaves the pre-rewrite copies reachable, and `log -S`/`--grep` still finds them, so a hash lifted from an old message or an earlier search can name a commit that is no longer in the history — including an earlier copy of the commit being written. Confirm every hash you cite with `git merge-base --is-ancestor <hash> HEAD`, and re-resolve it by subject when it fails.

**Rewriting messages in place**

A message routed through an editor — `rebase` reword/squash, or `git commit` with no `-m`/`-F` — is cleaned up with `strip`, which silently deletes every line beginning with `#`. Start no body line with `#` (`#access-form`, `#123`), or reword with `--cleanup=whitespace`. Messages supplied by `-F -` keep such lines.

Drive a scripted reword from the commit's own identity — match the subject in the editor script, or keep an explicit hash-to-message mapping. Todo line numbers silently shift with the range's base and overwrite whichever commit occupies the position. Afterwards, check each rewritten message against that commit's diffstat rather than its subject. (Positional sequencing is safe instead, but only for a straight reword-only pass with no reordering/dropping — see the rewriting-squashed-commits skill.)

When rewriting a commit range, follow [Rewriting](../../workbench/history/conventions.md#rewriting): pin the original tip under `refs/rewrites/`, inherit Git’s ref-update setting, and verify the affected branch tips. Pass only the overrides the rewrite requires.

`rebase --continue` opens an editor after a conflict even when no message is being changed, and blocks until it exits. Set `GIT_EDITOR=true` on any scripted invocation that can reach an editor, and `GIT_SEQUENCE_EDITOR` for `-i`.

---

## Gitmoji — emoji prefix for every commit

Use the **unicode emoji** (not shortcode) at the start of the subject.

### Most Common

| Emoji | Use                           |
| ----- | ----------------------------- |
| ✨    | Add feature                   |
| 🐛    | Fix bug                       |
| 🔒️    | Fix security or privacy issue |
| 🔥    | Remove code or files          |
| ♻️    | Refactor                      |
| 📝    | Documentation                 |
| 💄    | Style                         |
| ⚡️    | Performance                   |
| ✅    | Testing                       |
| ⏪️    | Revert changes                |
| 🔧    | Configuration                 |
| 🚀    | Deploy or release             |

Full list: https://gitmoji.dev
