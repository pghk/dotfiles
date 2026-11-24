# Copilot CLI session access

## Locate storage

Check `~/.copilot/session-state/<session-id>/` for raw session records and artifacts, and `~/.copilot/session-store.db` for the indexed store. Either can be available independently. When storage is elsewhere, establish the configured Copilot home or supplied archive before reporting it unavailable. The bundled store reader accepts `--db <path>` before its subcommand; its raw-event and artifact paths use `~/.copilot/session-state`.

Use the store for metadata, indexed search and checkpoints. Use raw `events.jsonl` files to verify conversation coverage: indexed turns can stop at an early summary and omit delegated work. An empty store query does not settle whether raw session records contain the evidence.

## Locate sessions and search

The bundled reader works through Python's read-only SQLite access from any harness:

```sh
python3 scripts/copilot/sessions.py --help
python3 scripts/copilot/sessions.py list '<branch>' '<since-iso>' --cwd '<worktree>'
python3 scripts/copilot/sessions.py search '<FTS5-query>' --sessions '<id>' --limit 20
python3 scripts/copilot/sessions.py events '<regex>' --agents --since '<iso>' --until '<iso>'
```

`list` selects sessions matching the branch OR exact cwd, ending at or after the given time. It returns ID, first/last indexed turns, turn count, indexed conversation size in bytes and summary. That size measures indexed text, not the full raw conversation. Widen beyond those candidates when metadata or indexing is incomplete, including sibling worktrees when relevant.

`search` searches indexed turns, checkpoints and artifacts using SQLite FTS5 syntax. Quote exact phrases inside the query. Results identify the session, source, timestamp and excerpt. `events` searches raw user/assistant messages and recorded reasoning with a case-insensitive Python regex; it includes agent IDs when `--agents` is passed. Bound it by session, time and excerpt width (`--width`) as needed.

To locate raw-only candidates, search for filenames first:

```sh
rg --no-ignore -l -i --glob 'events.jsonl' -- '<regex>' "$HOME/.copilot/session-state"
```

Confirm hits are conversational evidence rather than injected instructions or tool payloads. For custom raw-record locations, search and parse the located files directly; the reader's `--db` flag changes only its database path.

## Read conversation windows and artifacts

```sh
python3 scripts/copilot/sessions.py transcript '<id>' --turns 10-15
python3 scripts/copilot/sessions.py events . --sessions '<id>' \
  --since '<iso>' --until '<iso>' --agents --width 4000
```

The first command reads indexed turn windows. Without `--turns`, `transcript` also prints checkpoints and artifact paths, and `--paths <file>` annotates first touches of repository-relative paths listed in that file. Request whole indexed transcripts only when their size fits the caller's reading budget.

The second command reads raw conversation excerpts; `--sessions` accepts ID prefixes. Its rows identify session, timestamp, role, agent and excerpt. An excerpt is bounded and may end before the message does. For decisive text, locate that event in `<session-id>/events.jsonl` and parse its full JSON record, retaining the event ID or line number. The file has one event per line with `type`, `timestamp` and `data`. `user.message` and `assistant.message` hold `data.content`; assistant records can also hold `data.reasoningText`. Tool and subagent lifecycle events supply further evidence when a question depends on execution or delegation; the `events` command projects only message text.

Read relevant `plan.md` and files under the session's `files/` directory, following further artifact paths where they bear on the caller's question. Store checkpoints and artifact indexes are useful leads; verify their scope against raw events when completeness matters.

For ad hoc metadata queries, inspect the installed schema and query read-only rather than relying on a harness tool:

```sh
sqlite3 -readonly "$HOME/.copilot/session-store.db" '.schema sessions'
sqlite3 -readonly "$HOME/.copilot/session-store.db" '.schema turns'
```

`turns` supplies `session_id`, `turn_index`, `timestamp`, `user_message` and `assistant_response`. Select a local day with `date(timestamp, 'localtime')`, including sessions that began earlier. Page bounded queries until the final page is short. Other useful tables include `checkpoints`, `session_files` and `search_index`.

## Daily evidence helper

```sh
python3 scripts/copilot/collect.py --date YYYY-MM-DD \
  --exclude-session '<current-copilot-session-id-or-empty-string>' --output '<file>'
```

Supply the current ID when the caller is a Copilot session and wants itself excluded; otherwise pass an empty string. `--db` overrides the store path. This helper uses indexed turns for activity, so raw-only activity and messages missing from the index require separate investigation.

It writes `source`, `date`, `collected_at`, `status`, `warnings` and `data`:

- `data.sessions`: IDs, cwd, repository, branch, summary, the day's turn count and first/last timestamps, half-hour interaction windows, request previews (200 characters), and last reply preview (600).
- `data.usage`: the day's AIU, total, main/subagent split, models and the three costliest sessions with avoidable-cost flags from [session-cost](../../../../copilot/skills/session-cost/SKILL.md). Usage is `null` when unavailable. The helper loads that skill's Python module directly; no Copilot-only tool is required.

Exit 1 means partial evidence; read `warnings`. A complete exit covers the indexed collection, not raw-log completeness. `--help` lists flags. Validate with `python3 -m unittest discover -s scripts/copilot`.
