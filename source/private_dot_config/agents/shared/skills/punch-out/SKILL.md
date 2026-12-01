---
name: punch-out
description: "Use to punch out or clock out: run the end-of-day routines."
---

# Punch out

Collect evidence once, then run the routines below for one day: today in local time, or the date the user names. Keep that date across midnight. An invocation authorizes the daily-note write and the trial-log rows of routine 5; repository checks are read-only.

## Collect

Each collector takes `--date YYYY-MM-DD` and `--output <file>`, and writes one JSON file: `source`, `date`, `collected_at`, `status` (`complete` or `partial`), `warnings` and a source-specific `data`. Run them with `python3`, writing to `<session-files>/punch-out-YYYY-MM-DD/<name>.json`. `--help` lists the other flags. Exit 1 means partial evidence: report the coverage named in `warnings` as limited. A collector that fails to run, or is missing, leaves that source's coverage unknown.

1. [scripts/atuin.py](scripts/atuin.py): the directories the day's shell commands ran in; `data.paths` lists each once.
2. [scripts/jira.py](scripts/jira.py): the user's Jira activity. `data.activity` is the full `jira activity` output: the user's own field changes and comments, grouped under each issue's key, current status and summary. Its first line counts the issues and lists their keys; comments appear as previews. Read all of it, confirm every listed key is in the summary or deliberately omitted, and run `jira activity KEY` for any issue whose comments the summary depends on. It covers only the current day, so for a historical punch-out it is partial and Jira coverage is unknown. Read an issue's detail with the `jira-issue-read` skill only when its activity needs explanation.
3. Load [session-discovery](../session-discovery/SKILL.md), check every supported source, and use each available source's daily evidence helper for the same date. Write a separate `<source>-sessions.json` for each. Exclude the current session and its delegated runs where supported, only from the source recording this invocation; collect the other sources without that exclusion. Follow up in raw records when indexed activity is incomplete. Report unavailable sources and helper limitations explicitly; an unavailable helper leaves that source's daily activity and usage coverage unknown.
4. [scripts/git_activity.py](scripts/git_activity.py), after the others: commits, reflog events, worktrees and publication status of the repositories containing the day's work. Pass `--path` for each directory in the Atuin `data.paths` and each session `cwd`, and `--branch` for each branch a session records. It reports `unresolved_paths` that lie in no repository; investigate them using session context, and rerun with further `--path` for known source repositories.

Read the relevant JSON sections rather than loading whole files. Group evidence by repository and issue/concern, retaining timestamps and source IDs for follow-up. Branch metadata and commit dates are clues; local reflogs and conversation content establish work performed. Remote fetch events alone establish downloaded history.

## Routines

1. Summarize the day's work following [references/summary.md](references/summary.md), using the collected evidence, including Jira activity, for discovery, corroboration and relative emphasis. The per-session requests and last reply are a starting digest; read a session's messages where the digest is too thin to say what was done, using the source's `session-discovery` reference.
2. Write one combined summary across sources to the `Summary` section of the daily note with the `daily-note` skill, using `--append`. Deduplicate work discussed in multiple harnesses. Skip this when the summary found no substantive work.
3. Report publication status in chat from the stdout of `git_activity.py` (`publication_reports`, also stored per repository as `publication_report`). Show actionable `day_relevant` branches first and consolidate `historical` counts into one line per repository. Relevance uses branches the day's reflogs and sessions record and branches sharing their issue keys. All local branches except `trash/*` are checked; the full `publication` inventory stays in the evidence file for drill-down. Separate unpublished commits from upstream tracking gaps or ahead counts: commits reachable from another remote ref are published. Report incomplete checks explicitly.
4. Report the day's model usage in chat from each session collector's `data.usage`: one line per source with the total in its `unit`, the main/subagent split and the models carrying most of it; the top sessions (id, branch issue key or cwd, name or summary, spend); then, when `flags` are present, at most three suggestions, ordered by each flag's spend, that tie a session's flag to a change in habit (for example an inherited Opus subagent → pass an explicit model; cache re-writes after idle gaps → `/compact` or start fresh before a break; a call loop → narrow the prompt). When no flag fired or the collector computes none, say so rather than inventing advice. State each helper's accounting limits and the exclusion of the current session, which is still accruing. Spend in different units is never summed. It is `null` when the collector warned, leaving usage coverage unknown.
5. Log model-trial sessions. When the Obsidian vault note `Pi model routing.md` has a trial in progress, append the day's rows to that trial's log as its section directs, reading each session's messages for the outcome, and show the rows in chat. Skip this when no trial is in progress or no session ran on a trial model.

Publication status is current at collection time, even for a historical punch-out. Comparisons use cached remote refs and can be stale. Do not fetch, push, commit, or change branches as part of this routine.

Report each routine's outcome or skip reason concisely. Only the work summary belongs in the daily note; usage stays in chat.

Validate the collectors with `python3 -m unittest discover -s <skill-dir>/scripts` from the skill directory.
