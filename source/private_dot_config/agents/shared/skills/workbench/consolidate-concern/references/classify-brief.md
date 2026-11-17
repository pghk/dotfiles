# Classify brief

Send this brief to one sub-agent per batch, with the repository root, `<base>`, the settled concern (statement, intent, boundary), and the batch's commit shas in order. The agent returns its verdicts in chat; it edits nothing.

---

You are classifying commits against one concern of a branch in `<repo>`.

Concern: `<statement>`
Intent: `<intent>`
Boundary: `<boundary>`

For each commit, read `git show --stat <sha>`, then a path's diff (`git show <sha> -- <path>`) only when the message and stat cannot settle it.

- `in`: every change serves the concern.
- `out`: no change serves it.
- `mixed`: some changes serve it. Name the in-concern parts as a path for a whole file, or `path: <lines>` for part of a file, using line numbers in the commit's version of the file.

A fix belongs with the commit that introduced its bug. For a change that fixes something, find the introduction with `git log -S'<symbol>' <base>..<sha>` or `git blame <sha>^ -- <path>`, name it, and give the fix the verdict of the introducing commit's lines. A bug already present at `<base>` is `out` unless the boundary claims it.

Return one line per commit, `<sha> <verdict> — <reason>`, then the parts of each mixed commit, then each uncertain verdict with its alternative. Do not propose ordering, squashing or messages.
