# Inventory brief

Send this brief to one sub-agent per batch, with the repository root, `<base>` and the batch's commit shas in order. The agent returns its lines in chat; it edits nothing.

---

You are describing what each commit in `<repo>` changes, as evidence for consolidating the range `<base>..HEAD`.

For each commit, read `git show --stat --format=fuller <sha>`, then each path's diff (`git show <sha> -- <path>`) until you can state the commit's effect from the code. The message is the author's claim about the change; report it separately from what the diff shows.

Return one line per commit:

`<sha> <effect> — acts on: <components, rules, pages or files> — claims: <the message's stated reason or origin, or none>`

- `effect` is what changes in behavior or structure, in a reader's terms, read from the diff.
- When the commit has more than one effect, give each with its paths.
- When the message or diff shows the commit corrects behavior that an earlier commit introduced, name that commit by sha and subject under `claims`. Report only testimony: a cited commit, or a stated cause. Do not infer origin from blame or proximity.

Do not judge whether a commit belongs to any concern, and do not propose ordering, squashing or messages.
