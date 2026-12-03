---
name: describe-changeset
description: >
  Write a PR description for a branch: the behavior it changes, why, and what reviewers must weigh before merging. Not a code review, and does not create the PR.
disable-model-invocation: true
---

# Describe Changeset

A PR description explains a change to a reviewer who has the diff and the commits but not the tickets, conversations, and decisions behind them. It says what the system does differently after merge, why that is wanted, and which choices the reviewer is being asked to accept. It is a [commit message](../commit/SKILL.md) at the level of a feature: the change is the actor, effects come before mechanism, reasons come from recorded intent, and the development process stays out.

Apply [Express Intent](../../principles/principle-express-intent/SKILL.md) when selecting the reasoning the description carries.

## Gather intent

Establish intent from its governing sources before describing the code:

1. **Request:** the ticket ([jira-issue-read](../../jira-issue-read/SKILL.md)) and any brief, spec, or plan under `.notes/<concern>/`.
2. **Accepted decisions:** chat sessions for the concern ([session-discovery](../../session-discovery/SKILL.md)), and project documentation the branch adds or changes.
3. **Commit messages** in `git log <base>..HEAD`, against the PR's actual base (`develop`, `main`, or the parent PR branch in a stack).
4. **The diff**, to confirm what the change does and to find effects no source mentions.

Done when every significant effect has a reason traced to sources 1–3 or is marked as having none. A later accepted decision governs an earlier one; surface conflicts the sources leave unresolved. Describe an effect with no recorded reason without supplying a benefit.

Ask the user, one question at a time, only for what no source settles: unreleased companion PRs, external deployment ordering, rollout constraints, or an ambiguous audience.

## Write

Open with a paragraph in which the change is the actor: what it enables, prevents, or changes, for whom, in terms they would recognize. Follow with why: the problem or goal it serves. A reviewer reading only that paragraph knows what merging does and why it is wanted.

A change can affect two audiences, and each gets its own section:

- **Behavior:** what the product's users (families, school staff, operators) can now do, see, or have happen differently, grouped by outcome rather than by file or commit. Each item names who experiences it. Markup, components, and styling are not behavior; describe what a user notices, or nothing.
- **For developers:** when the change alters shared code, tooling, or conventions teammates build on, what their future work now does differently: what to use, what to stop using, what rule to follow. Name the components, classes, or commands they will reach for, and link the documentation that holds the full contract.

Then add only the other sections that carry information:

- **Decisions:** choices a reviewer might otherwise question: a departure from legacy or neighbouring behavior, a deliberate omission, or one approach taken over a credible alternative. One or two sentences each, naming the choice and the reason that decided it.
- **Reach:** who sees the change on merge, what gates it, and every observable effect that escapes the gate or the stated scope, described as what a user or caller would see differ. Include shared behavior no automated test covers.
- **Before or after merging:** companion PRs, production migrations, config values, environment variables, flag steps.
- **Trying it:** one command or URL, only when not already documented.

Outside the developer section, name a file, class, or route only when it is the only way to say which thing is meant, or when the reviewer needs it to act. Link project documentation for standing contracts instead of restating them.

For a stack, state the shared purpose, merge order, and stack-wide facts once at the top. Each PR then opens with what it contributes to that purpose.

## Keep out

- Inventories of edits, files, classes, routes, or commits; the diff and log show them.
- Mechanism visible in the diff, unless it explains a decision.
- The development process: what was tried, verified, ruled out, or corrected along the way.
- Review checklists ("Confirm X", "Verify Y"). State the decision or risk and its reason; the reviewer chooses what to check.
- "This PR adds…", hedging, and filler.

## Check the draft

- Read the opening paragraph alone. What merging does, and why, is clear without the diff.
- Each behavior item names a user and what they experience. An item about components or markup moves to the developer section, rewritten as what a developer now does, or is removed.
- For each claimed benefit or reason, name its source. Remove any without one.
- If a sentence would fit another change touching the same files, it describes code rather than this change. Make it specific or remove it.
- Every observable effect outside the stated scope or gate appears.

## Conventions

- Plain declarative sentences, one thought each. Use the codebase's names for concepts; do not invent terms.
- Length follows the reasoning reviewers need: a routine PR fits in 150–300 words; a feature carries more reasoning, never more inventory.
- Output in chat, or save to `.notes/<concern>/` when the user wants a durable draft.
