---
name: inventory-commits
description: >
  Describe what each commit in a range does, read from its diff in separate contexts, as evidence for other history work.
disable-model-invocation: true
---

Produce one entry per commit in `<base>..<head>` (default `HEAD`), stating what the commit does as read from its diff. The diffs are read in sub-agent contexts so they stay out of this conversation. Nothing is edited or rewritten.

1. List the range with `git rev-list --reverse <base>..<head>`.
2. Dispatch one sub-agent per batch with [references/brief.md](references/brief.md), the repository root, `<base>`, and the batch's shas in order. A batch is about 20 commits, fewer when the diffs are large.
3. Return the entries in chat, in range order. The inventory is complete when every sha from step 1 has an entry.

The inventory is evidence for a later decision. It proposes no grouping, order or message.
