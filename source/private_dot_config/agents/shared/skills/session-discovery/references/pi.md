# pi session access

## Locate storage

In this configuration the agent directory is `~/.config/agents/pi`, with sessions under `sessions/`. Check explicit session-directory configuration first: the launcher's `--session-dir`, `PI_CODING_AGENT_SESSION_DIR`, or `sessionDir` in the agent's `settings.json`. `PI_CODING_AGENT_DIR` identifies an alternate agent directory. An uncustomized pi installation uses `~/.pi/agent/sessions/`.

Set `PI_SESSIONS` to the verified sessions directory. Pass it explicitly to bundled collectors so access from another harness uses the same storage. A session supplied through `--session <file>` can also live outside that directory; include known files when the caller's scope requires them.

## Locate sessions and search

Files are grouped by working directory and named `<timestamp>_<session-id>.jsonl`. Each begins with a `session` header containing `id`, `timestamp`, `cwd` and optional `parentSession`. Read the header to identify the session; directory names and modification times are candidate filters. Sessions can span days. Branch metadata is absent from the header; use conversation references and Git evidence when the caller needs branch attribution.

Search for candidate files, then bounded hits (substitute the caller's regex):

```sh
rg --no-ignore -l -i --glob '*.jsonl' -- '<regex>' "$PI_SESSIONS"
rg -n -i --max-count 10 --max-columns 600 --max-columns-preview -- '<regex>' '<session-file>'
```

Raw hits can come from system prompts, tool output or copied history. Verify them in parsed conversation before treating them as evidence of work.

## Read conversation windows

Each JSONL entry has a `type` and ISO `timestamp`. Tree entries also have `id` and `parentId`. A `message` entry carries `message.role` and `message.content`: user content can be a string; content arrays contain `text`, `thinking`, `toolCall` and other blocks. `toolResult` messages hold tool output. Start with user and assistant text; inspect relevant tool calls/results separately for file changes or artifact paths.

This prints dialogue from an inclusive range of file lines without loading system prompts or tool results into the agent context:

```sh
python3 - '<session-file>' <first-line> <last-line> <<'PY'
import json
from itertools import islice
import sys
path, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
with open(path) as stream:
    for number, line in enumerate(islice(stream, first - 1, last), first):
        entry = json.loads(line)
        message = entry.get('message', {})
        if message.get('role') not in ('user', 'assistant'):
            continue
        content = message.get('content', '')
        text = content if isinstance(content, str) else '\n'.join(
            part.get('text', '') for part in content if part.get('type') == 'text')
        if text:
            print(f"\n{number}: {entry['id']} parent={entry.get('parentId')} {entry['timestamp']} {message['role']}\n{text}")
PY
```

File order records activity across branches. Follow `parentId` from a chosen entry to recover its conversation lineage. `compaction` and `branch_summary` entries contain navigation summaries; original messages remain in raw history. `custom_message` entries can carry extension-injected context. Inspect these entries when they qualify the selected conversation.

A fork's header points to its parent file with `parentSession`, and its file can repeat inherited entries. Match entry IDs and timestamps across those files to distinguish inherited context from new work. Follow relevant child files and tool-result artifact paths when delegated work matters. The daily collector labels names beginning `subagent-` as delegated runs; the name is a convention, not a complete relationship inventory.

## Daily evidence helper

For a caller requesting a local calendar day's activity and usage:

```sh
python3 scripts/pi/collect.py --date YYYY-MM-DD --sessions-dir "$PI_SESSIONS" \
  --exclude-session '<current-pi-session-id-or-empty-string>' --output '<file>'
```

When running in pi, use `PI_SESSION_ID` if available; the helper excludes that session and its transitive forks. When the caller is outside pi and wants all pi activity, pass `--exclude-session ""`. Omitting the flag uses `PI_SESSION_ID`; an unidentified current session makes today's evidence partial.

The helper writes `source`, `date`, `collected_at`, `status`, `warnings` and `data`:

- `data.sessions`: IDs, cwd, name, kind, transcript path, the day's turn count and first/last timestamps, half-hour interaction windows, request previews (200 characters), and last reply preview (600). Inherited messages are attributed once, to the oldest loaded file containing them.
- `data.usage`: estimated USD from assistant-message token prices, with total, main/subagent split, models and the three costliest sessions. Other usage entry types are outside this helper's accounting; these are estimates, not billed amounts. It computes no avoidable-cost flags.

Exit 1 means partial evidence; read `warnings`. Activity previews support discovery; use the raw records for deeper questions. `--help` lists flags. Validate with `python3 -m unittest discover -s scripts/pi`.
