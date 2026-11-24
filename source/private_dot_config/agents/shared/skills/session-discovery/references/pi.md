# pi session access

## Read-only access from any harness

The bundled reader uses Python's standard library and explicit paths. It needs no running pi process, pi tools, packages, credentials or `PI_*` environment variables. Run commands from the skill directory or use the script's absolute path:

```sh
python3 scripts/pi/sessions.py list --sessions-dir '<sessions-dir>' --cwd '<exact-cwd>'
python3 scripts/pi/sessions.py search '<regex>' --sessions-dir '<sessions-dir>' --limit 20
python3 scripts/pi/sessions.py read '<session-file>' --lines 120-145
python3 scripts/pi/sessions.py read '<session-file>' --lines 130 --raw --max-chars 12000
```

`--help` on the reader and its subcommands defines flags and output bounds. Output is JSONL with file/session/entry locators; diagnostics go to stderr. Exit 0 means the scoped query succeeded (including empty results), 1 indicates partial/unreadable records, and 2 means invalid arguments. Search limits and text truncation bound the result, not the underlying conversation. Increase the scope or text cap for decisive evidence.

`list` reads headers, recursively including nested native sessions and omitting `subagent-artifacts` copies. `search` matches decoded user/assistant text, injected context and summaries, avoiding system/tool noise and JSON escaping. `read` selects inclusive physical lines; its default view previews that conversation content. `--raw` previews serialized native records for tool, system, state or other fields. These are raw-history access methods, not a reconstruction of model-visible context.

The reader opens files read-only. Pi's runtime session-opening APIs can migrate records, and even `loadEntriesFromFile()` can append a missing trailing newline; use the bundled reader for evidence inspection.

## Locate storage

In this configuration sessions normally live under `~/.config/agents/pi/sessions/`. Resolve storage from evidence of the recorded launch:

1. An explicit session file/archive, or the launch's `--session <file>`.
2. `--session-dir`, then `PI_CODING_AGENT_SESSION_DIR`, then the startup project's resolved `sessionDir` setting. Project `.pi/settings.json` overrides the agent-directory `settings.json`; relative session-directory settings resolve from the startup cwd.
3. The agent directory's `sessions/`. `PI_CODING_AGENT_DIR` overrides that directory; this configuration uses `~/.config/agents/pi`, while an uncustomized installation uses `~/.pi/agent`.

Use a verified root with `--sessions-dir`. Custom roots can directly contain JSONL files instead of encoded cwd subdirectories. Include external files and delegated-session locations when relevant. The reader's current environment does not establish an earlier process's configuration. A `--no-session` run has no native session file.

Inside pi's shell tool, optional `PI_SESSION_FILE` and `PI_SESSION_ID` identify the current persistent session. `PI_PROVIDER`, `PI_MODEL` and `PI_REASONING_LEVEL` describe the current selection, not historical calls. Other harnesses can supply paths directly without these variables.

## Session identity and search scope

Default filenames are `<timestamp>_<session-id>.jsonl`, grouped by encoded cwd. Custom IDs/layouts and delegated `session.jsonl` files also occur. The `session` header governs identity:

- `id`: native session ID, distinct from entry IDs and extension run IDs.
- `version`: native format version; a missing version denotes the legacy linear format.
- `timestamp`: creation time, not the activity window.
- `cwd`: recorded session cwd; commands and children can work elsewhere.
- `parentSession`: optional related parent file. The records and launch context distinguish copied history from a fresh delegated launch.

An exact `--cwd` filter omits sibling worktrees and children with another cwd. Widen it when relevant. The latest `session_info.name` supplies the display name; earlier names remain historical metadata. Headers contain no Git branch, repository identity or issue key; conversation/tool evidence and Git records establish those associations.

Search hits can include inherited conversation or quoted instructions. Confirm relevance around the hit and retain its native entry ID. For native fields outside the dialogue projection, use bounded `read --raw` or a targeted file search:

```sh
rg -n -i --max-count 10 --max-columns 600 --max-columns-preview -- '<regex>' '<session-file>'
```

Sessions span days. Entry `timestamp` values are ISO strings; nested `message.timestamp` values are Unix milliseconds. Select activity by entry timestamps converted to the target timezone, rather than filename or mtime. A physical line window can contain multiple branches.

## Native records

Versions 2 and 3 link tree entries through `id` and `parentId`; version 1 is linear. Unknown entry types and custom roles remain available through raw reading.

| Record | Content and provenance |
| --- | --- |
| `message`, role `user`/`assistant` | `message.content` is a string or content blocks. Dialogue uses `type: "text"`; images and opaque provider signatures have separate representations. Assistant fields include `provider`, `model`, optional provider-reported `responseModel`, `usage`, `stopReason`, `errorMessage`. Error/aborted replies can be incomplete. |
| `message`, role `toolResult` | `toolName`, `toolCallId`, `content`, optional `details`, `isError` and nested-call metadata. Join `toolCallId` to an assistant `toolCall` block's `id`; its `name`/`arguments` describe the request. Truncated bash output can name `details.fullOutputPath`, whose temporary file may expire. |
| `message`, role `bashExecution` | A direct shell execution, with `command`, `output`, exit/cancellation/truncation fields and optional `fullOutputPath`; distinct from model-invoked bash tool results. |
| `message`, role `system` | Prompt/tool declarations and later `sections` patches plus `toolsAdded`/`toolsRemoved`. |
| `custom_message` | Injected context with `customType`, `content`, `details`, `display`. Preserve its provenance even when the runtime converts it to user-role model context. |
| `custom` | Extension state under `customType`/`data`, outside model-visible conversation. |
| `compaction`, `branch_summary`, `context_edit` | Context-history records described below. |
| `session_info`, `label` | Session names and entry bookmarks (`targetId`, `label`). |
| `model_change`, `thinking_level_change`, `usage` | Selection changes and standalone model-attributed accounting. Assistant records identify individual replies; a selected model can be a virtual/router model. |

Parse errors leave gaps and cause a partial reader exit. A live file can end with an incomplete JSON record; re-read after its writer advances. Physical lines locate records; IDs link their ancestry. A partial text preview also leaves unread content even if the scoped read exits successfully.

## Branches, context and forks

Distinguish three views:

- **Raw history:** all persisted entries, including abandoned paths, original content and context-edit records.
- **A selected lineage:** index non-header entries by `id`, walk `parentId` from a chosen hit/leaf to a root, then reverse. A missing parent limits the reconstruction. In-memory `/tree` navigation can move the leaf without appending, so the last physical entry does not establish a live process's current selection. Session-tree branches are independent of Git branches.
- **Model-visible context:** the selected lineage with transformations applied up to the point examined. The installed `buildSessionProjection()` describes this view and retains source entries alongside projected messages.

On its lineage, the latest `compaction` substitutes a summary for older context, retaining the range beginning at `firstKeptEntryId` and then later entries. A self-reference retains none of the earlier entries. Optional `systemMessage` holds the prompt/tool checkpoint. Original records remain readable.

`branch_summary.fromId` identifies the path being left; `parentId` identifies where the continuing branch attaches. Follow `fromId` for abandoned work. `context_edit.targetId` names an earlier entry: `replacement: null` omits it from subsequent model context, while `replacement.content` replaces its content. Edits are branch-relative and leave the raw original intact. Apply only the relevant lineage and cutoff when reconstructing what a model saw.

A fork's `parentSession` points to its source. Depending on the entry point, it can copy a selected path or the full tree. Compare entry IDs/timestamps and recorded launch context to identify inheritance; a child header time alone is not an ownership index. Parent links also serve fresh delegated launches. Missing parents limit provenance recovery even if the child retains copied entries.

## Daily evidence helper

```sh
python3 scripts/pi/collect.py --date YYYY-MM-DD --sessions-dir '<sessions-dir>' \
  --exclude-session '' --output '<file>'
```

The command collects all pi activity in the helper's scope, suitable for callers in other harnesses. To exclude the current pi session and its transitive forks, supply that native session ID instead of the empty string. Omitting the flag uses `PI_SESSION_ID`; an unidentified current session makes today's evidence partial. `--help` lists flags.

The JSON envelope has `source`, `date`, `collected_at`, `status`, `warnings` and `data`:

- `data.sessions`: IDs, cwd, first recorded name, kind, transcript path, daily turn count, first/last timestamps, half-hour interaction windows, request previews (200 characters) and last reply preview (600). Inherited messages are attributed once to the oldest loaded file containing them. Names beginning `subagent-` are classified as delegated; raw metadata supplies later names and stronger relationships.
- `data.usage`: estimated USD from assistant-message token prices, total, main/subagent split, models and the three costliest sessions. Other usage entry types are outside this helper's accounting. These are estimates, not billed amounts; no avoidable-cost flags are computed.

Exit 1 means partial evidence; read `warnings`. Unlike the general reader, this collector silently skips malformed JSON and selects files modified since the requested day's start. It gathers user/assistant messages across branches. Preserved/copied mtimes, external files and malformed records require separate investigation; a complete exit certifies only this scope.

For broader accounting, inspect assistant `message.usage`, standalone `usage`, summary entries' optional usage, and tool results' optional nested usage. Establish direct-call versus aggregate ownership before combining child records and receipts. Inherited copies and mirrored streams can repeat calls. `reasoning` is already part of `output`; `cacheWrite1h` is a subset of `cacheWrite`. Preserve accounting units and the priced/estimated nature of `usage.cost`.

## Format authority and verification

The installed pi package supplies `docs/session-format.md`, `docs/message-types.md`, `docs/environment-variables.md` and `dist/core/session-manager.js`. Here it is under `/opt/homebrew/lib/node_modules/@earendil-works/pi-coding-agent`; elsewhere locate it from the resolved `pi` executable or package-manager installation. This is format evidence for unusual records, not a dependency of the reader.

Run `python3 -m unittest discover -s scripts/pi` for reader and collector coverage. Reader tests execute from another working directory with all `PI_*` variables removed and cover read-only access, decoded search, bounded/raw reading, completion references and partial-record diagnostics. Runtime context projection and extension retention remain outside that suite.
