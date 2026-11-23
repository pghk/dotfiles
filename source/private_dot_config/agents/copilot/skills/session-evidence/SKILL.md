---
name: session-evidence
description: "Collect a day's Copilot CLI sessions and AI credit usage as evidence, and read a session's turns in depth. Use when a skill needs the day's Copilot session activity."
---

# Copilot session evidence

Run `python3 scripts/collect.py --date YYYY-MM-DD --exclude-session <current-session-id> --output <file>` from this skill's directory. Omit `--exclude-session` when the caller is not itself a Copilot session. `--help` lists the other flags.

The collector reads `~/.copilot/session-store.db` read-only and writes one JSON file:

- `source`, `date`, `collected_at`, `status` (`complete` or `partial`) and `warnings`.
- `data.sessions`: each session with turns on the day: `id`, `cwd`, `repository`, `branch`, `summary`, `turns`, `first`, `last`, half-hour `interaction_windows`, each `requests` entry (first 200 characters) and the day's `last_reply` (first 600).
- `data.usage`: the day's AIU (`total`, `main`, `subagent`, `by_model`) and the three costliest sessions with their avoidable-cost `flags` from the `session-cost` skill. It is `null` when usage could not be read.

Exit 1 means partial evidence; the affected coverage is named in `warnings`.

## Reading a session in depth

Query the store with `session_store_sql` and `source: "local"`. `date(timestamp, 'localtime')` selects the local day, including turns of sessions that began earlier. Page with `OFFSET` until a page comes back short:

```sql
SELECT turn_index, substr(user_message, 1, 2000) AS user_text,
       substr(assistant_response, 1, 4000) AS assistant_text
FROM turns
WHERE session_id = '<id>' AND date(timestamp, 'localtime') = '<date>'
ORDER BY turn_index LIMIT 20 OFFSET <n>
```
