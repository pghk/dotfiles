# Inventory brief

Send this brief to one sub-agent per batch, with the repository root, `<base>` and the batch's commit shas in order. The agent returns its entries in chat; it edits nothing.

---

You are describing what each commit in `<repo>` changes, as evidence for work on the range `<base>..HEAD`.

For each commit, read `git show --shortstat --format=fuller <sha>`, then each path's diff (`git show <sha> -- <path>`) until you can state the commit's effect from the code. The message is the author's claim about the change; report it separately from what the diff shows.

Return one entry per commit:

`<sha> <subject> — <effect> — acts on: <components, rules, pages or files> — size: <files changed>, +<insertions> -<deletions> — adds to: <sha and subject, or none> — claims: <the message's stated reason or origin, or none>`

- `effect` is what changes in behavior or structure, in a reader's terms, read from the diff. When the commit has more than one effect, give each with its paths.
- `adds to` names an earlier commit in `<base>..<sha>^` that introduced the thing this commit adds to or changes: the file, function, rule, value or component. Find the introducing commit with `git log --oneline <base>..<sha>^ -- <path>` or `-S'<symbol>'`. Report it as a fact about the diff, without judging whether this commit corrects, completes or extends the earlier one. Write `none` when everything the commit touches predates `<base>`.
- `claims` reports only testimony: a cited commit, a stated cause, or a stated reason.

Do not judge whether a commit belongs to any concern, and do not propose ordering, squashing or messages.
