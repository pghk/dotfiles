# pi session access

## Locate storage

Pi persists native session records as JSONL files. Read them with read-only filesystem operations: runtime session-opening APIs can migrate files, and even `loadEntriesFromFile()` can append a missing trailing newline.

When running inside pi's shell tool, inspect `PI_SESSION_FILE` and `PI_SESSION_ID` to locate the current persistent session exactly. Pi injects these variables for each tool execution; they are not required for access from another harness. `PI_PROVIDER`, `PI_MODEL` and `PI_REASONING_LEVEL` describe the currently selected model, not historical calls. A `--no-session` run has no native session file.

Locate other records in this order:

1. An explicit session file or archive supplied by the caller, or a file named in a recorded launch's `--session` option.
2. The launch's `--session-dir`, then `PI_CODING_AGENT_SESSION_DIR`, then the startup project's resolved `sessionDir` setting. Project `.pi/settings.json` overrides the agent-directory `settings.json`; relative session-directory settings resolve from the startup cwd.
3. The agent directory's `sessions/`. `PI_CODING_AGENT_DIR` overrides the agent directory; this configuration uses `~/.config/agents/pi`. An uncustomized installation uses `~/.pi/agent`.

Set `PI_SESSIONS` to a verified directory covering the requested records, then pass it explicitly to the bundled collector. A custom session directory can directly contain JSONL files instead of encoded cwd subdirectories. Include known external files and delegated-session locations when the caller's scope requires them. The current reader's environment does not establish how an earlier pi process was launched.

## Locate sessions and search

Default storage groups sessions by an encoded working directory, with filenames `<timestamp>_<session-id>.jsonl`. Custom IDs and storage layouts are supported; delegated sessions can be named `session.jsonl`. The header, rather than the filename, identifies the session:

| Header field | Meaning |
| --- | --- |
| `type: "session"`, `version` | File identity and format version; a missing version denotes the legacy linear format. |
| `id` | Native session ID, distinct from message-entry IDs and subagent run IDs. |
| `timestamp` | Session creation time, not the full window of activity. |
| `cwd` | Recorded session working directory; tool commands and delegated children can work elsewhere. |
| `parentSession` | Optional path to a related parent session file; inspect records and launch metadata to distinguish copied context from a fresh delegated launch. |

A header-only inventory avoids loading transcript bodies. Pass an exact cwd to narrow it, or an empty string for all cwd values:

```sh
python3 - "$PI_SESSIONS" '<cwd-or-empty-string>' <<'PY'
import json
from pathlib import Path
import sys
root, cwd = Path(sys.argv[1]).expanduser().resolve(), sys.argv[2]
for path in sorted(root.rglob('*.jsonl')):
    if 'subagent-artifacts' in path.parts:
        continue
    try:
        with path.open(encoding='utf-8-sig') as stream:
            header = json.loads(stream.readline())
        if header.get('type') != 'session' or (cwd and header.get('cwd') != cwd):
            continue
        print(json.dumps(dict(file=str(path), bytes=path.stat().st_size,
            **{key: header.get(key) for key in ('id', 'timestamp', 'cwd', 'parentSession')})))
    except (OSError, ValueError) as error:
        print(f'{path}: {error}', file=sys.stderr)
PY
```

An exact cwd filter omits sibling worktrees and children with another cwd. Widen it when those are relevant. The latest `session_info.name` supplies the display name; earlier names remain useful historical metadata. Session headers contain no Git branch, repository identity or issue key. Use conversation/tool evidence and Git records for those associations.

Search candidate files, then bounded hits (substitute the caller's regex):

```sh
rg --no-ignore -l -i --glob '*.jsonl' --glob '!**/subagent-artifacts/**' -- '<regex>' "$PI_SESSIONS"
rg -n -i --max-count 10 --max-columns 600 --max-columns-preview -- '<regex>' '<session-file>'
```

Raw hits can come from system prompts, tool output or inherited conversation. Verify them in decoded message text. JSON escaping can also hide a phrase spanning newlines; for phrase-sensitive searches, apply Python `re` or string matching to parsed text blocks. Sessions span days: filter activity by entry timestamps, not the filename or filesystem mtime. Entry timestamps are ISO strings; nested `message.timestamp` values are Unix milliseconds. For a local day, convert timestamps to the target timezone before selecting the date.

## Read conversation windows

Native format versions 2 and 3 link tree entries through `id` and `parentId`; version 1 is linear. Preserve unknown entry types and custom roles for targeted inspection.

| Record | Useful content |
| --- | --- |
| `message`, role `user` or `assistant` | Conversation text in `message.content`: a string or content blocks. Select `type: "text"` for dialogue. Images and opaque provider signatures need separate handling. |
| `message`, role `assistant` | `provider`, `model`, optional provider-reported `responseModel`, `usage`, `stopReason` and `errorMessage`. Error/aborted responses can be incomplete. |
| `message`, role `toolResult` | `toolName`, `toolCallId`, `content`, optional `details`, `isError` and nested-call metadata. |
| `message`, role `bashExecution` | A direct shell execution: `command`, `output`, exit/cancellation/truncation fields and optional `fullOutputPath`. |
| `message`, role `system` | Prompt/tool declarations. Later `sections` patches and `toolsAdded`/`toolsRemoved` describe changes to the runtime context. |
| `custom_message` | Extension-injected context: `customType`, `content`, `details`, `display`. Keep its provenance even when the runtime presents it to the model as user-role text. |
| `custom` | Extension state under `customType` and `data`; it does not contribute model-visible conversation. |
| `compaction`, `branch_summary`, `context_edit` | Context-history records described below. |
| `session_info`, `label` | Session names and entry bookmarks (`targetId`, `label`). |
| `model_change`, `thinking_level_change`, `usage` | Selection changes and standalone model-attributed accounting. Assistant records identify the model used for individual replies; a selected model can be a virtual/router model. |

This previews dialogue and context summaries from an inclusive range of physical file lines, with a 6,000-character cap per entry. Increase the cap for decisive text; a truncation marker leaves that entry only partly read:

```sh
python3 - '<session-file>' <first-line> <last-line> <<'PY'
import json
from itertools import islice
import sys
path, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
cap = 6000
with open(path, encoding='utf-8-sig') as stream:
    for number, line in enumerate(islice(stream, first - 1, last), first):
        try:
            entry = json.loads(line)
        except ValueError as error:
            print(f'{path}:{number}: {error}', file=sys.stderr)
            continue
        kind, message = entry.get('type'), entry.get('message', {})
        if kind == 'message' and message.get('role') in ('user', 'assistant'):
            role, content = message['role'], message.get('content', '')
        elif kind == 'custom_message':
            role, content = f"custom:{entry.get('customType')}", entry.get('content', '')
        elif kind in ('compaction', 'branch_summary'):
            role, content = kind, entry.get('summary', '')
        else:
            continue
        text = content if isinstance(content, str) else '\n'.join(
            part.get('text', '') for part in content if part.get('type') == 'text')
        if text:
            print(f"\n{number}: {entry['id']} parent={entry.get('parentId')} {entry['timestamp']} {role}\n{text[:cap]}")
            if len(text) > cap:
                print(f'[truncated: {len(text)} characters total]')
PY
```

Parse failures leave coverage gaps. A file being written can end with an incomplete JSON record; re-read it after the writer advances. Retain physical line numbers as locators and entry IDs as tree identities.

For execution evidence, join assistant `toolCall` blocks' `id` to tool results' `toolCallId`. The call's `name`/`arguments` describe the request; the result's content, `details` and `isError` describe the recorded outcome. A truncated bash result can name `details.fullOutputPath`; read that file when the omitted output matters. Temporary outputs may have expired. Inspect `bashExecution` separately from model-invoked bash tool results.

## Follow branches, context and forks

File order records append chronology across branches. A bounded line window can contain several alternative paths. To recover the lineage of an explicit hit or selected leaf, index non-header entries by `id`, walk `parentId` to a root, then reverse that path. Stop and report a missing parent rather than attaching the entry to a nearby line. Session-tree branches are separate from Git branches.

Three views answer different access questions:

- **Raw history:** all persisted entries, including abandoned paths, original content and context-edit records.
- **A selected lineage:** only the ancestry of a chosen entry. In-memory `/tree` navigation can move the leaf without appending a record; the last physical entry alone does not establish a live process's current selection.
- **Model-visible context at that point:** the selected lineage with context transformations applied up to that point. Pi's installed `buildSessionProjection()` describes this projection and retains source entries alongside projected messages.

`compaction` stores a summary and `firstKeptEntryId`. On its lineage, the latest compaction substitutes its summary for older context and retains the range beginning at `firstKeptEntryId`, followed by later entries. A self-reference retains none of the earlier entries. Optional `systemMessage` holds the prompt/tool checkpoint. Raw earlier messages remain readable.

`branch_summary` stores `summary` and `fromId` for a path being left; `parentId` identifies where the continuing branch attaches. Follow `fromId` when the abandoned work itself matters. `context_edit` targets an earlier `targetId`; `replacement: null` omits it from subsequent model context, while `replacement.content` replaces its content. Edits are branch-relative and preserve the original raw record. Reconstructing what a model saw requires the relevant lineage and cutoff, rather than applying every later edit in the file.

A fork's `parentSession` points to its source file. Depending on the entry point, it can copy a selected path or the source's full tree. Compare entry IDs and timestamps with the parent to distinguish inherited context from newly recorded work; the child's header time alone is not an ownership index. Parent links also serve fresh delegated launches, so inspect the actual overlap. Missing parent files limit provenance recovery even when the child still holds a copy.

When delegated work or a run's saved reports matter, load [pi-subagents records](pi-subagents.md). That reference covers the installed extension's run/session identities, receipts, native child sessions and artifact locations.

## Daily evidence helper

For a caller requesting a local calendar day's activity and usage:

```sh
python3 scripts/pi/collect.py --date YYYY-MM-DD --sessions-dir "$PI_SESSIONS" \
  --exclude-session '<current-pi-session-id-or-empty-string>' --output '<file>'
```

When running in pi, use `PI_SESSION_ID` if available; the helper excludes that session and its transitive forks. When the caller is outside pi and wants all pi activity, pass `--exclude-session ""`. Omitting the flag uses `PI_SESSION_ID`; an unidentified current session makes today's evidence partial.

The helper writes `source`, `date`, `collected_at`, `status`, `warnings` and `data`:

- `data.sessions`: IDs, cwd, name, kind, transcript path, the day's turn count and first/last timestamps, half-hour interaction windows, request previews (200 characters), and last reply preview (600). Inherited messages are attributed once, to the oldest loaded file containing them. The helper uses the first recorded name and labels names beginning `subagent-` as delegated runs; raw metadata supplies later names and stronger relationship evidence.
- `data.usage`: estimated USD from assistant-message token prices, with total, main/subagent split, models and the three costliest sessions. Other usage entry types are outside this helper's accounting; these are estimates, not billed amounts. It computes no avoidable-cost flags.

Exit 1 means partial evidence; read `warnings`. The helper considers files modified since the start of the requested day and silently skips malformed JSON lines. It collects user/assistant messages across the file's branches, rather than reconstructing one model-visible lineage. Copied files with preserved mtimes, external session locations and unparseable records need separate investigation; a complete exit certifies only this collection's scope. `--help` lists flags. Validate with `python3 -m unittest discover -s scripts/pi`.

## Usage records and format authority

For accounting beyond the helper's scope, inspect assistant `message.usage`, standalone `usage` entries, summary entries' optional `usage`, and tool results' optional nested usage. Establish whether a value is a direct call or an aggregate before summing it with child-session records or extension receipts. Inherited copies and mirrored event streams can repeat the same calls. `reasoning` tokens are already part of `output`; `cacheWrite1h` is a subset of `cacheWrite`. Record both the unit and the priced/estimated nature of `usage.cost`.

The installed pi package supplies `docs/session-format.md`, `docs/message-types.md`, `docs/environment-variables.md` and `dist/core/session-manager.js` as format and projection authorities. Here it is under `/opt/homebrew/lib/node_modules/@earendil-works/pi-coding-agent`; elsewhere locate the package from the resolved `pi` executable or its package-manager installation. Inspect the installed declarations when a record differs from this guide. The command recipes are manually executable access examples; automated coverage in this skill covers the daily collector.
