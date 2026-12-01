---
name: pi-model-routing
description: "Review or update Pi's startup model and subagent role models: a new, deprecated or failing model, a price change, or a periodic refresh."
---

# Pi Model Routing

Keep Pi's startup model and each subagent role's model, alternates and allow-list matched to what the login can use, what it costs, and what current evidence supports.

Invoking this skill authorizes one blind-check `researcher` run and the verification probes below. It authorizes no other delegation.

## Ownership

| What | Where |
| --- | --- |
| Startup model, role pins, thinking levels, allow-lists, role descriptions | `$PI_CODING_AGENT_DIR/settings.json`. Machine-local: chezmoi seeds it once and does not track it. |
| Provider-neutral routing rules | `$PI_CODING_AGENT_DIR/APPEND_SYSTEM.md`, tracked in chezmoi. Model IDs stay out of tracked files. |
| Evidence, open trials, dates to revisit | The Obsidian vault note `Pi model routing.md`. |

Read the note and the settings first. The note's revisit dates and open trials set the agenda, and its date bounds what counts as new.

## Procedure

1. **Test what is configured.** `pi --list-models` is the roster this login can use; the cached `models-store.json` also lists models the login is refused. Send every configured model a minimal request:

   ```sh
   jq -r '[.defaultProvider + "/" + .defaultModel, .subagents.agentOverrides[]?.model, .subagents.modelScope.agents[]?.allow[]?] | unique[]' "$PI_CODING_AGENT_DIR/settings.json" |
   while read -r model; do
     printf '%s\t' "$model"
     pi -p --no-session --no-tools --no-extensions --thinking low --model "$model" 'Reply with exactly: OK' 2>&1 </dev/null | tail -n 1
   done
   ```

   A line that does not end in `OK` is a broken pin. Report it first: it needs a replacement whatever else the review finds.

2. **Collect what changed** since the note's date, from the pages of the provider that bills this login: rates including cached input, long-context tiers, and promotions with their end dates; deprecation notices; release notes for models new to the roster; data-retention terms. The model vendor's API prices are a different price list. For `github-copilot`, start from [Models and pricing](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing), [Supported models](https://docs.github.com/en/copilot/reference/ai-models/supported-models) and the [changelog](https://github.blog/changelog/). Read the available thinking levels from `pi --help`.

3. **Collect evidence per role.** Prefer a benchmark that measures the role's job: review precision and recall for `reviewer`, codebase question answering for `scout` and `oracle`, merge quality for `worker` and the lead. Record each result's harness and effort level, mark vendor-run results, and treat a gap of one or two points as a tie.

4. **Run the blind check** before forming a recommendation: one `researcher` run that is not told the current assignment, following [references/blind-check.md](references/blind-check.md). Fetch its main sources yourself before accepting a difference. A draft that matches the current settings in every role is unconfirmed until the blind result agrees with it.

5. **Price a lead change** against real usage. The note carries a script that reprices recent session tokens at each candidate's rates. [session-token-economics](../session-token-economics/SKILL.md) explains the cost split of a single session.

6. **Propose, then wait.** Give one table: role, current, proposed, reason, cost effect. List separately anything that touches a tracked file. Edit nothing until the user approves.

7. **Apply each role's four parts together:** the pin, the thinking level, the allow-list, and the description. A description states the role's purpose, its default, and each alternate with a condition the lead can decide from the task alone, in at most 512 bytes. An alternate missing from the allow-list is refused at launch.

8. **Verify by observation:**
   - A fresh process starts on the configured model:

     ```sh
     printf '%s\n' '{"id":"1","type":"get_state"}' |
       env -u PI_MODEL -u PI_PROVIDER -u PI_REASONING_LEVEL pi --mode rpc --no-session 2>/dev/null |
       jq -c 'select(.id=="1") | .data | {model: .model.id, thinking: .thinkingLevel}'
     ```

   - `subagent({ action: "models" })` shows each role's model and thinking level.
   - A launch with a model outside one role's allow-list is refused, and a default launch of each changed role answers a one-word probe.

9. **Update the note:** choices, alternates, models left out, evidence with links and effort levels, claims not checked against their source, open trials, and dates to revisit.
