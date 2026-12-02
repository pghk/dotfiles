---
name: identify-aim
description: >
  Work out with the user what a commit range set out to do, why, and how each commit relates to that aim. Read-only.
disable-model-invocation: true
---

Agree with the user what `<base>..<head>` (default `HEAD`) was for, then state each commit's relation to that aim. The result is the brief, returned in chat. Nothing is edited or rewritten.

Apply **Evidence**, **Session lookup** and **The brief** from [conventions](../conventions.md).

## 1. Inventory

Use the inventory already in this conversation for the range, or produce one by following [inventory-commits](../inventory-commits/SKILL.md).

## 2. Agree the aim

This conversation is the main work. Before opening, read any notes under `.notes/<concern>/` and any spec or glossary files touched in the range as context (treating the user as authority where notes are stale). Open with a brief, informal guess that explains the inventory: "It looks like you reworked *mechanism* so that *problem* was solved, and extended it to *scope*; the rest looks like *what the remainder is*. Is that right?"

Refine it over as many rounds as it takes. Test each slot against the inventory entries it does not explain, and look sessions up to check a slot. The step ends when the user agrees the aim.

## 3. Relate each commit

Propose a relation for every commit in the range, using the definitions in the brief. Name a commit whose changes have different relations as mixed, and say which part has which. Record each grouping or separation the user decides as a settled boundary, with the reason they gave.

## 4. Return the brief

Post the brief in the format [conventions](../conventions.md) gives. It is complete when it holds the agreed aim, a relation for every commit in `git rev-list <base>..<head>`, and every boundary the user settled.

Run the skill again on a sub-range to find the aim of a narrower concern inside this one.
