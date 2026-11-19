---
name: punch-out
description: "Use to punch out or clock out: run the end-of-day routines."
---

# Punch out

Gather evidence once, then run the routines below for one day: today in local time, or the date the user names. Keep that date across midnight. An invocation authorizes the daily-note write; repository checks are read-only.

## Gather

Run [scripts/gather.py](scripts/gather.py) with `python3`, passing `--date YYYY-MM-DD`, `--exclude-session <current-session-id>` and `--output <session-files>/punch-out-YYYY-MM-DD.json`. Use `--help` for additional paths or an alternate local session database.

The JSON is shared input for every routine: local-host Atuin timestamps and paths, same-day session metadata, half-hour interaction windows, each request (first 200 characters) and the last reply (first 600) of the day, discovered repositories and worktrees, the day's AI usage (below), dated commits (each marked `own` when authored by the repository's configured user) and reflog events, Jira activity, branch issue keys, and current publication status. Managed dotfile paths resolve through chezmoi. Raw shell commands are omitted.

Read the relevant JSON sections rather than loading the entire file. Exit 1 means partial evidence: inspect warnings and report the affected coverage. Investigate unresolved paths using session context; add known source repositories with `--path` and rerun when needed. Missing sources or inaccessible repositories leave coverage unknown.

For today's punch-out the JSON's `jira` field holds the full `jira activity` output: the user's own Jira field changes and comments, grouped under each issue's key, current status and summary (defined by `~/.config/go-jira/config.yml` and `templates/activity`). Its first line counts the issues and lists their keys; comments appear as previews (block count and opening line). Read the whole field, confirm every listed key is in the summary or deliberately omitted, and run `jira activity KEY` for any issue whose comments the summary depends on. It always covers the current day, so for a historical punch-out it is null and Jira coverage is unknown. Read an issue's detail with the `jira-issue-read` skill only when its activity needs explanation. A `jira` failure (for example an expired login) is a warning; report that coverage as unknown.

Group evidence by repository and issue/concern, retaining timestamps and source IDs for follow-up. Branch metadata and commit dates are clues; local reflogs and conversation content establish work performed. Remote fetch events alone establish downloaded history.

## Routines

1. Summarize the day's work with the `summarize-sessions` skill, supplying the gathered evidence, including Jira activity, for discovery, corroboration and relative emphasis. The per-session requests and last reply are a starting digest; the skill reads a session's turns wherever the digest is too thin to say what was done.
2. Write that summary to the `Summary` section of the daily note with the `daily-note` skill. Skip this when the summary found no substantive work.
3. Report publication status in chat using stdout's `publication_reports` (also stored per repository as `publication_report`). Show actionable `day_relevant` branches first and consolidate `historical` counts into one line per repository. Relevance uses local daily branch/checkouts, same-day sessions' branch metadata, and branches sharing their issue keys; session metadata remains a clue. All local branches except `trash/*` are checked; the full `publication` inventory stays in the evidence file for drill-down. Separate unpublished commits from upstream tracking gaps or ahead counts: commits reachable from another remote ref are published. Report incomplete checks explicitly.

4. Report the day's AI usage in chat from the JSON's `usage` section: one line with total AIU, the main/subagent split and the models carrying most of it; the top sessions (id, branch issue key, summary, AIU); then at most three suggestions, ordered by each flag's AIU, that tie a session's `flags` to a change in habit (for example an inherited Opus subagent → pass an explicit model; cache re-writes after idle gaps → `/compact` or start fresh before a break; a call loop → narrow the prompt). When no flag fired, say so rather than inventing advice. Close by pointing to `/session-cost <id>` for detail. `usage` counts only the day's calls and excludes the current session, which is still accruing; say so. It is null when the collector warned, leaving usage coverage unknown.

Publication status is current at collection time, even for a historical punch-out. Comparisons use cached remote refs and can be stale. Do not fetch, push, commit, or change branches as part of this routine.

Report each routine's outcome or skip reason concisely. Only the work summary belongs in the daily note; usage stays in chat.

Validate the collector with `python3 <skill-dir>/scripts/test_gather.py`.
