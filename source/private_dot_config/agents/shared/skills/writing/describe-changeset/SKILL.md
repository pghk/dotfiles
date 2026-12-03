---
name: describe-changeset
description: >
  Write a PR description for a branch: what reviewers need to know before merging. Not a code review, and does not create the PR.
disable-model-invocation: true
---

# Describe Changeset

Write a PR description a reviewer can read in under a minute: what changes on merge, what escapes any gate, which decisions or risks need human eyes, and what must happen before or after merging.

**Bitbucket and GitHub already display commit messages and the diff.** Do not summarize either. Focus on cross-cutting context, blast radius, and judgment calls that are not obvious from reading the files.

## Gather context

Read the range against the PR's actual base (`develop`, `main`, or the parent PR branch in a stack):

```bash
git log <base>..HEAD --oneline
git diff <base>..HEAD --stat
```

Skim the commit messages and key diffs to check proactively for:

- **Gate and blast radius** — what guards the change, who is affected today, and which shared/ungated touchpoints escape the gate
- **Routes / entry points** — added or removed HTTP endpoints, CLI commands, or scheduled jobs
- **Environment variables & config** — new or changed runtime config (distinguish production vs. test-only)
- **Schema / migrations** — whether any migration is production or test-only
- **Dependencies & build changes** — new packages or build entry points and why they were added
- **Test coverage** — which mechanics are already pinned by automated tests so you do not ask reviewers to re-verify them

## Ask only what isn't in the repo

Infer gates, routes, env vars, migrations, and local dev shortcuts from the codebase first. Ask **one question at a time**, and only for facts the repo cannot settle: unreleased companion PRs, external deployment ordering, rollout constraints, or target audience when ambiguous.

## Structure

Use only the sections that add information. Omit empty sections. For stacked PRs, put shared facts (merge order, stack table, absence of migrations/deps/companion PRs) once at the top and do not repeat them in each PR.

### What is [feature]?

Two or three sentences max, only when reviewers are unlikely to know the feature or external system.

### What changes on merge

Lead with who is affected and what gates the change. If the PR is gated, explicitly call out any shared or ungated touchpoints that escape the gate. Link to project docs for domain models or architecture instead of summarizing them.

### New entry points

Compact table (method, path, handler, non-obvious constraint such as auth or redirect behavior).

### Deployment dependencies

Companion PRs, production migrations, config values, or feature-flag steps required before enabling.

### New environment variables

Table: `VARIABLE_NAME` | required/optional | purpose. Group by service when more than one is involved.

### Things worth a close look

Only genuine **judgment calls, untested risks, intentional divergences from existing/legacy behavior, or deliberate scope deferrals**—1–2 lines each. Name the file or boundary and the specific decision or risk.

### Local verification

One command or URL, only when non-obvious and not already documented.

## Keep out

- Commit-by-commit recaps or bullet lists mirroring `git log`.
- Code tours: narrating internal validation branches, helper/enum/trait names, or implementation details visible in the diff.
- Generic review filler ("Verify ownership checks", "Verify failure handling", "Verify batch-loading invariants") on straightforward or already-tested code.
- Repeated boilerplate across stacked PRs (restating middleware names, "no prod env vars", or gate rules in every PR).
- First-person narration, hedging, or throat-clearing ("This PR adds…", "We decided…").

## Conventions

- Target ~100–250 words for a routine PR; keep bullets to 1–2 lines and prefer tables over prose lists.
- Write in neutral declarative or third-person imperative.
- Output directly in chat, or save to `.notes/<concern>/` when the user wants a durable draft on disk.
