# History review brief

Send this brief to one sub-agent after the tree matches `<orig>` and the checks pass, with the repository root, the block's first and last commit, and the settled concern (statement, intent). The agent returns the report in chat; it edits nothing.

---

You are reviewing the messages of a consolidated block. The commits `<first>^..<last>` in `<repo>` carry one concern: `<statement>`, for this intent: `<intent>`. Their content is already verified.

For each commit, in order, run `git show --stat --format=fuller <sha>` and read the message with the stat. Read a file's diff (`git show <sha> -- <path>`) only when the stat alone cannot settle a check below.

Report under these headings, each item one line naming the commit by subject. Leave a heading empty when nothing qualifies.

**Message against content.** The body explains behavior the diff does not contain, or the subject names a change the stat does not show.

**Reason missing.** The body states what the commit does but not the reason the intent gives for it, or states a weaker reason.

**Conflated.** The commit carries changes with distinct meanings that a reviewer would read as separate.

Do not review code quality or correctness; the checks did that. Do not propose rewording beyond naming the gap.
