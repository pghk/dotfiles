import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { StringEnum } from "@earendil-works/pi-ai";
import { Type } from "typebox";

const DEFAULT_MAX_CHARS = 50_000;
const MIN_MAX_CHARS = 1_000;
const MAX_MAX_CHARS = 120_000;

const gitShowSchema = Type.Object({
	rev: Type.String({
		description: "Commit SHA, ref, or range (e.g. abc1234 or base..head).",
	}),
	mode: Type.Optional(
		StringEnum(["stat", "patch", "message"] as const, {
			description:
				"stat (default): fuller header and diffstat; patch: fuller header and diff; message: fuller header only.",
		}),
	),
	paths: Type.Optional(
		Type.Array(Type.String(), {
			description: "Optional repository-relative paths to restrict output.",
		}),
	),
	repo: Type.Optional(
		Type.String({
			description: "Optional repository path (defaults to cwd).",
		}),
	),
	maxChars: Type.Optional(
		Type.Integer({
			description: `Maximum output characters (default ${DEFAULT_MAX_CHARS}, max ${MAX_MAX_CHARS}).`,
		}),
	),
});

export default function (pi: ExtensionAPI): void {
	pi.registerTool({
		name: "git_show",
		label: "Git Show",
		description: "Inspect committed Git metadata, diffstats, or path-scoped patches read-only.",
		promptSnippet: "Inspect committed Git metadata, diffstats, and patches read-only",
		promptGuidelines: [
			"Use git_show to inspect committed commits, commit messages, diffstats, or path-scoped patches without shell access.",
		],
		parameters: gitShowSchema,
		async execute(_toolCallId, params, signal, _onUpdate, ctx) {
			const rev = params.rev.trim();
			if (!rev || rev.startsWith("-")) {
				return {
					content: [{ type: "text", text: `Invalid rev: ${JSON.stringify(params.rev)}` }],
					details: { rev, mode: params.mode ?? "stat", truncated: false, exitCode: 2 },
					isError: true,
				};
			}

			const mode = params.mode ?? "stat";
			const cwd = params.repo?.trim() || ctx.cwd;
			const maxChars = Math.min(Math.max(params.maxChars ?? DEFAULT_MAX_CHARS, MIN_MAX_CHARS), MAX_MAX_CHARS);
			const isRange = rev.includes("..");

			const args = ["--no-pager"];
			if (isRange) {
				args.push("log", "--reverse", "--format=fuller");
				if (mode === "stat") args.push("--stat");
				else if (mode === "patch") args.push("-p");
			} else {
				args.push("show", "--format=fuller");
				if (mode === "stat") args.push("--stat");
				else if (mode === "message") args.push("--no-patch");
			}
			args.push(rev);

			const paths = (params.paths ?? []).map((p) => p.replace(/^@/, "").trim()).filter(Boolean);
			if (paths.length > 0) {
				args.push("--", ...paths);
			}

			const result = await pi.exec("git", args, { cwd, signal, timeout: 15_000 });
			if (result.code !== 0) {
				const err = (result.stderr || result.stdout || `git exited with code ${result.code}`).trim();
				return {
					content: [{ type: "text", text: err }],
					details: { rev, mode, truncated: false, exitCode: result.code },
					isError: true,
				};
			}

			const raw = result.stdout;
			const truncated = raw.length > maxChars;
			const text = truncated
				? `${raw.slice(0, maxChars)}\n\n[truncated at ${maxChars} chars of ${raw.length}; narrow with paths or inspect one commit at a time]`
				: raw;

			return {
				content: [{ type: "text", text }],
				details: { rev, mode, truncated, exitCode: 0 },
			};
		},
	});
}
