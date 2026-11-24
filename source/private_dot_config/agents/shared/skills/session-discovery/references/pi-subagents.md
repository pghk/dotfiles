# pi-subagents records

Load this reference when delegated work, saved reports or parent/child relationships matter. It describes the optional `pi-subagents` extension installed with this pi configuration. Read existing files directly from any harness; runtime management tools are session-scoped and are not required for historical access. The extension also supports external-CLI agents and generic commands, so confirm the launch and transcript format before applying native pi parsing.

## Resolve a run to its conversation

Keep these identities separate:

| Identity | Authority |
| --- | --- |
| Native session ID | The `session` header's `id` in the child's JSONL file. |
| Native entry ID | An entry's `id`, linked to its ancestor through `parentId`. |
| Subagent run ID | The extension's launch/resume receipt, completion notice, run metadata or status. |
| Workflow child | A run can also carry `parentWorkflowRunId` and `workflowKey`; inspect its child session separately. |

A resume can assign a new run ID while continuing the same native child session. Session names can change with it. Deduplicate conversation by canonical session file and entry identity, not by counting run receipts.

Start in the parent session:

1. Inspect `subagent` tool calls for the requested task, cwd, context and output destination. Tool results' `details` can carry `runId`, `asyncDir`, `results`, and saved paths. A dispatch receipt identifies launched work; terminal results and child records establish what was recorded afterward.
2. Inspect `custom_message` entries with `customType: "subagent-notify"`. Their `details.runs` rows carry run identity and saved-location hints. Where `sessionLabel` is `"Session file"`, `sessionValue` supplies the saved session path; inspect its header to establish the format. Other labels can describe a different artifact.
3. Follow those exact paths. For an async run, read `status.json` under `asyncDir`; a running child's path can be in `steps[].sessionFile`, and a completed run can also have top-level `sessionFile`. `outputFile` and per-result paths lead to saved reports. Preserve the native header's ID separately from the status object's session/run fields.

This lists completion references without emitting the parent conversation. Pass a run ID to select it, or an empty string for all recorded completions:

```sh
python3 - '<parent-session-file>' '<run-id-or-empty-string>' <<'PY'
import json
import sys
path, selected = sys.argv[1:]
with open(path, encoding='utf-8-sig') as stream:
    for number, line in enumerate(stream, 1):
        try:
            entry = json.loads(line)
        except ValueError as error:
            print(f'{path}:{number}: {error}', file=sys.stderr)
            continue
        if entry.get('type') != 'custom_message' or entry.get('customType') != 'subagent-notify':
            continue
        for run in entry.get('details', {}).get('runs', []):
            if selected and run.get('runId') != selected:
                continue
            print(json.dumps(dict(line=number, entry=entry['id'],
                **{key: run.get(key) for key in ('runId', 'agent', 'status', 'asyncDir', 'sessionLabel', 'sessionValue')})))
PY
```

A missing completion notice leaves the tool receipt, native session and other artifacts as discovery routes; it does not establish that no child ran.

## Native child sessions and inherited context

Common layouts beside a parent named `<parent-stem>.jsonl` are:

```text
<parent-dir>/<parent-stem>/<run-id>/run-<n>/session.jsonl
<parent-dir>/<parent-stem>/forks/<run-id>/<timestamp>_<session-id>.jsonl
```

Explicit session-directory settings and headless launches can place them elsewhere. Returned paths govern discovery; the directory layout is a fallback. Recursive header inventory from the pi reference includes these nested native files.

The child's header records the launching file as `parentSession`; nested children point to their immediate parent. A fresh-context child can have that link without inherited conversation. A fork starts from a selected parent lineage. Context preparation can transform inherited blocks, so compare record identities and the recorded launch context rather than assuming byte-identical copies. Classify parent messages as inherited context, not a second performance of the work.

The child's cwd can be a separate worktree or repository. A `subagent-...` session name is useful evidence of delegation, while launch records, header links and metadata provide stronger relationships. Read the child with the native pi format and bounded-window methods, following relevant grandchildren in the same way.

## Reports, metadata and event mirrors

Common artifact roots are `<parent-session-directory>/subagent-artifacts/`, `<project>/.pi/subagents/artifacts/`, and user-scoped temporary directories. Explicit output destinations can place reports elsewhere. Per-run artifacts can include:

- `<run-id>_<agent>_input.md`: saved task input.
- `<run-id>_<agent>_output.md`: saved agent output.
- `<run-id>_<agent>_meta.json`: `parentSessionId`, task, model/requested model, timing, usage, exit and acceptance metadata, and `transcriptPath` when available.
- `<run-id>_<agent>_transcript.jsonl` or another debug JSONL artifact: a mirrored/projected transcript, with a schema that can differ from native sessions. Inspect its first record. A normalized artifact can expose `recordType`, `sourceEventType`, `role`, `text` and `message` instead of native session entry types.
- `outputs/<run-id>/...`: managed relative output files; use the actual saved path from the receipt.

Async runtime artifacts commonly live under `<temp-root>/async-subagent-runs/<run-id>/`. Resolve that root from the receipt's `asyncDir`; it can be user/OS scoped or configured through `PI_SUBAGENTS_TEMP_ROOT`. `status.json` describes lifecycle state, `events.jsonl` mirrors lifecycle and child-session events, and `output-<n>.log` supplies a readable tail. These are alternate views of the run, not additional independent conversations. Prefer the native session for dialogue, metadata for relationships, and the saved output for the final report.

Workflow receipts can lead to `<temp-root>/chain-runs/<workflow-id>/` or project-local `.pi/subagents/chain-runs/`, with child outputs and workflow state. Follow explicit child run/session paths instead of treating a workflow's aggregate output as every child's transcript.

Run artifacts have retention policies. One-shot async result files are consumed after notification, and replay/output archives are temporary. Missing metadata limits recoverability; it does not negate an existing native session. Status/receipt usage can aggregate calls also present in native child sessions, so account for one representation of those calls. Parent session totals alone can omit background child usage.

Format authority is the installed extension's `docs/observability.md`, with native fork/artifact layout in `src/shared/fork-context.js` and `src/shared/artifacts.js`. Here the package is under `~/.config/agents/pi/npm/node_modules/pi-subagents`. These access recipes have manual verification; this skill's automated tests cover the daily collector, not extension retention or artifact lifecycles.
