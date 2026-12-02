# History review brief

Send this brief to one sub-agent with the repository root, the commits to review in order, and the brief for the range when one exists. The agent returns the report in chat; it edits nothing.

---

You are reviewing the messages of rewritten commits in `<repo>`: `<shas>`. The rewrite left the range's final tree unchanged.

`<brief>` states the range's aim, each commit's relation to it, and the boundaries the user settled. Treat a settled boundary as decided: do not report a grouping or separation it covers. When no brief is given, skip the check that needs the aim.

For each commit, in order, inspect its message and diffstat (via `git_show` or `git show --stat --format=fuller <sha>`). Read a file's diff (`git_show` in `patch` mode or `git show <sha> -- <path>`) only when the stat alone cannot settle a check below.

Report under these headings, each item one line naming the commit by subject. Leave a heading empty when nothing qualifies.

**Message against content.** The body explains behavior the diff does not contain, or the subject names a change the stat does not show.

**Reason missing.** The body states what the commit does but not the reason the aim gives for it, or states a weaker reason.

**Conflated.** The subject cannot name the commit's change without joining two effects.

Do not review code quality or correctness. Do not propose rewording beyond naming the gap.
