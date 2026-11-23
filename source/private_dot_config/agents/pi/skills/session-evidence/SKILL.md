---
name: session-evidence
description: "Collect a day's pi sessions and estimated model spend as evidence, and read a session's messages in depth. Use when a skill needs the day's pi session activity."
---

# pi session evidence

Run `python3 scripts/collect.py --date YYYY-MM-DD --output <file>` from this skill's directory. The current session is excluded through `$PI_SESSION_ID`, along with sessions forked from it, such as its subagents; `--exclude-session` overrides the id. `--help` lists the other flags.

The collector reads pi's session files read-only and writes one JSON file:

- `source`, `date`, `collected_at`, `status` (`complete` or `partial`) and `warnings`. Collecting today without a current session id is `partial`, because the current session is then included.
- `data.sessions`: each session with messages on the day: `id`, `cwd`, `name`, `kind` (`subagent` for delegated runs, otherwise `main`), `turns`, `first`, `last`, half-hour `interaction_windows`, each `requests` entry (first 200 characters), the day's `last_reply` (first 600) and the `transcript` file. Sessions record no branch.
- `data.usage`: spend estimated from token prices, in USD (`unit` says so), as `total`, `main`, `subagent` and `by_model`, with the three costliest sessions. The figures are estimates and not billed amounts, so they are not comparable with AIU. Subagent runs are counted once, from their own session files. No avoidable-cost flags are computed.

A session file starts with a `session` header followed by one JSON object per line. Entries of `type` `message` carry `timestamp` and `message` with `role` (`user`, `assistant`, `toolResult`, `system`) and `content` parts of `type` `text`. A fork's file repeats its parent's entries before its own, so the collector attributes each entry to the oldest file that holds it.

## Reading a session in depth

Read the `transcript` file. Select the day's entries by `timestamp`; the timestamps are UTC, and the local day usually spans two UTC dates. In a forked session, only entries dated after the `session` header are its own.
