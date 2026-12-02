---
name: plan-qa
description: >
  Write a manual browser QA plan for a branch. Use for "what should QA check" or "how do we verify this in staging/preview". Not a reviewer briefing (describe-changeset).
disable-model-invocation: true
---

# Plan QA

Write for a tester who knows the application but has never seen its source. Give them the few browser checks that could catch real breakage. Every expectation must be observable on screen.

## Establish what changed

Read the range before writing anything:

```
git log --oneline <base>..HEAD
git diff --stat <base>..HEAD
```

Then read each commit's message and diff. The diff tells you what changed; the message tells you what problem it solves and therefore what "broken" would look like. Where a commit claims something was unused or unreachable, note it — that claim is the branch's biggest QA-visible risk, because it is the one thing the author could not prove without a browser.

Read the views and routes involved, not just the controllers. What the user sees is decided in the template.

## Establish what's reachable and already covered

Before sorting changes into kinds, confirm two things:

- **Reachable surface:** which routes and flags a real user can reach today versus what sits behind a gate and is still under construction. Scope every check below to the reachable surface. For anything still gated and unfinished, add one short paragraph describing what's there, including known rough edges (a control that isn't wired up yet, a link that errors), so a tester who stumbles onto it isn't surprised — write no checks against it.
- **Existing coverage:** what automated browser tests or visual-diff artifacts (such as before/after gallery captures) already cover the branch. When visual captures are supplied, summarize intentional visual shifts in a brief upfront note so a tester scanning them doesn't file false defects, and write no manual checks for static visual changes the captures already show.

## Sort every change into one of four kinds

Include a manual check only if a live defect could harm a real user flow in a way automated tests and visual captures cannot catch.

**New or changed behaviour with breakage risk.** Check failures that would break a flow, lose feedback, or harm accessibility or interaction. Give the old and new expectations when a tester might otherwise report the new behaviour as a bug.

**Low-risk polish or intentional visual shift.** Mention it only if a tester comparing screens might otherwise report it as a defect.

**Touched but unchanged.** Name the failure to watch for — "sign-in does nothing, errors, or lands somewhere unexpected" — and give the shortest route to seeing it. Check only what the branch could break.

**Invisible.** Omit it.

## Setup

Open the plan with **Required state**: list the accounts, permissions, test data, environment state, and any inputs the tester cannot find by browsing, such as a direct link to a specific record. If nothing is needed, say so.

Follow with **Setup hints** in separate bullets where useful. Give known ways to find or prepare the required state. Name a source or contact only when it is established. For anything that depends on work outside the browser, state the condition that must hold; leave who does the work, how, and in what order to the people doing it.

## Write expectation-first checks

Give each check a heading and lead with **Expect:** and the observable result. Then add short, unnumbered bullets pointing to the page, control, or scenario that exposes it. Leave routine navigation and action choices to the tester. Specify a stimulus or order only when it changes the outcome being checked.

Use UI labels and relative URLs (`/forgot-password`). Never name a class, file, config key, route name, or environment variable.

If two responses must be **identical**, say that any difference is a defect, including wording, styling, and position. If only specific values must match, name those values. Call out deliberately unchanged behaviour when the tester might otherwise expect a difference.

## Account for the environment the tester is in

Confirm what is fixed in the target environment before adding a conditional check. Give one expectation for a fixed condition. If the condition varies, give the tester a way to tell which case applies.

- A gate a prior visit may already have satisfied — a cached credential, an existing session — is an acceptable alternate outcome in the same check.
- A feature that may be on or off: name a page where it is known to be on, so "off here" is distinguishable from "broken". Confirm in the code that the tell you are naming actually renders — a feature being active does not mean it is visible, and an invented signifier sends the tester hunting for something that was never there. Where a feature genuinely has no visible presence, say so and give a behavioural check instead.
- A threshold counted per server: the stated number is a lower bound. Say so, or the tester will report a false negative when the limit does not trip.
- A quantity you cannot predict: ask them to record what actually happened.

## Check each scenario is worth a person's time

Count what the tester physically does. A step that reads "submit until it blocks" is a hundred form fills and button clicks if the threshold is high, and no one will do it. Anything driven by repeated submission of a form carrying a payload is a manual check only at small numbers; above roughly a dozen it belongs in an automated test, and the plan should say so and mark it untested rather than leave a step nobody completes.

Do not describe a POST as though it were a URL the tester can load. Loading a page and submitting a form are different actions and often hit different limits, gates, and handlers.

Where a threshold is out of manual reach, the mechanism can usually still be checked somewhere cheaper — a lower threshold on a sibling form proves the same machinery works, releases, and doesn't catch ordinary use.

## Order checks so they don't block each other

Some checks leave the tester locked out, rate limited, with a consumed one-time token, or with state that changes later results. Put those last and say why. For every such state, say how long it lasts and how to escape it, because they will enter it by accident.

## Ask for observations, not just pass/fail

Ask for an observation only where the outcome is genuinely unpredictable in advance and useful to the branch author — how many attempts a threshold took, which way a configuration was set, how an unpredictable failure actually presented. Attach the ask to the relevant check. Most checks resolve cleanly against the stated expectation and need nothing further — don't manufacture a reporting ask for those, and don't collect them into a closing summary section that restates every check.

## Keep out

- Checks that restate the commit messages.
- Anything already covered by automated tests or before/after visual captures, unless live browser interaction is the only place the failure can appear.
- Checks that merely confirm an intended improvement looks as coded when nothing meaningful breaks if it is off.
- Requests to read diffs or logs, query a database, or inspect infrastructure.
