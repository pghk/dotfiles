# Pi-Specific System Instructions

Pi appends these instructions to its system prompt. They define Pi-specific skill discovery, subagent runtime and routing, and extension behavior; harness-agnostic guidance remains in `AGENTS.md`.

## Pi Subagent Runtime and Routing

Pi subagent runtime and role configuration come from https://github.com/nicobailon/pi-subagents. Pi settings and runtime own agent identity, model, context, and launch behavior; the primary agent and active work-method skill own delegation purpose, intent, and integration.

Each role's catalog description names its default model and its alternates, with the condition for choosing each. Omit `model` to run the default; pass an alternate as the per-run `model` only when its condition holds. Report which model ran alongside a child's result, so the user can compare models on real work.

The primary session carries its whole context on every turn, so discovery output it reads directly is billed again on each later turn. When delegation is authorized, send codebase discovery that needs more than a few reads to `scout` and work from its summary.

Build `workflowScript` task prose as an array joined with `"\n"`. Do not embed Markdown or backticks in a JavaScript template literal.

List agent capabilities once per session, not once per dispatch. The roster does not change between dispatches, and each listing costs a turn that is then billed for the rest of the run.

When independent review is warranted, use `reviewer` for scoped, broad, or final-fix review. Use `oracle` for material architecture decisions. Reviewer selection is conditional on the active work method and risk, not tied to delegated plan execution. Review dispatches name the exact repository, immutable target/source or bounded artifact, acceptance authority, requested depth, and expected output; point to stable paths instead of copying session history.

## Custom Pi Extensions

Custom extensions live in `~/.config/agents/pi/extensions`.

- `copilot-usage` — polls and displays GitHub Copilot plan usage (credits/premium/chat).
- `custom-footer` — renders the session status line (token usage, cost, cwd).
- `model-pricing` — adds a model picker UI annotated with per-model token pricing.
