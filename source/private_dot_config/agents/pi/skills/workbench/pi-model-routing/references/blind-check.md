# Blind check

The blind check tests whether the current configuration is anchoring the recommendation. A `researcher` assigns models to roles from the roster and the evidence alone, and the result is compared with the draft.

## Launch

- **Agent:** `researcher`, one run, fresh context.
- **Working directory:** a new empty temporary directory, so no local configuration is in reach.
- **Model:** a model whose family holds no role in the current settings, passed as the per-run `model`. Where every family holds a role, use the family holding the fewest and discount its recommendations for itself.
- **Output:** bind a report file with `output`.

## Brief

Fill the bracketed parts. Leave the current assignment out of every one of them.

```text
Goal: produce a blank-slate, evidence-based assignment of AI models to agent roles in a coding-agent harness. Today is [date].

This is a blind check. A current assignment exists and is deliberately withheld so that it cannot anchor you. Do not read any local configuration, settings, session, or dotfile on this machine; work only from this brief and from web sources. Do not favour a model because of its vendor, including the vendor of the model you are running on. Every recommendation must trace to a cited source or be labelled as your inference.

Models available, all billed through [provider]: [roster from `pi --list-models`].

Take prices from [provider billing page], including cached-input rates, long-context tiers and any promotion starting or ending near today. Use this provider's prices, not vendor API prices.

Roles to fill. Each launch uses exactly one model, with a thinking level from [levels from `pi --help`].
[One numbered entry per role: what it does, its tools and limits, and its measured token profile where known. Include the lead session.]

Workload: [languages, frameworks and typical tasks].

Owner priorities: [cost posture and where paying more is acceptable].

Questions to answer:
A. For each role, the best default and one or two alternates worth trying, with a thinking level only where evidence supports one.
B. For the lead, a comparison of at least four candidates from different vendors and price points.
C. Whether the top-priced tier is supported by evidence for any role.
D. Which available models should not be used at all, and why.
E. Any policy that affects use on proprietary code, such as data retention.
[Further questions that test a premise of the current draft, worded without revealing it.]

Evidence to look for: provider changelog and deprecation notices, vendor release notes, independent coding and code-review benchmarks, and practitioner reports. State each benchmark's harness and effort setting, flag vendor self-reported results, and do not over-read gaps of one or two points.

Stay bounded: three to four research angles, one tighter follow-up pass, at most about 15 kept sources. Where evidence cannot answer a question, say so and stop there.

Output, in this order: a table of role, default, thinking level, alternates, price, evidence basis and confidence; the answers, each under 150 words with sources; contradictions and missing evidence; sources kept and rejected. Write the report to the bound output file and keep the final message to five lines.
```

## Reading the result

- Fetch the source behind every difference from the draft before accepting it. Check the figure, the effort level, and who ran the benchmark.
- Discount a recommendation that favours the researcher's own family and rests on a narrow gap.
- Where the result and the draft agree, the draft stands. Where they differ and the source holds, the draft changes.
- Record claims that were not checked against their source in the vault note.
