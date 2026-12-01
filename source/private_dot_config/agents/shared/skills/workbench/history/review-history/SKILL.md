---
name: review-history
description: >
  Review rewritten commits in a fresh context: whether each message matches its diff, gives its reason, and names one effect. Read-only.
disable-model-invocation: true
---

Check a set of commits after a rewrite, in a context that did not make them. Nothing is edited.

1. Choose the commits. On the first review of a range, take every commit in it. After that, take only the commits changed since the last review.
2. Dispatch one sub-agent with [references/brief.md](references/brief.md), the repository root, the commits in order, and the brief from [conventions](../conventions.md) when the conversation holds one.
3. Return its report in chat.

Fixing what it reports belongs to the caller. A fix changes commits; review those again by starting at step 1.
