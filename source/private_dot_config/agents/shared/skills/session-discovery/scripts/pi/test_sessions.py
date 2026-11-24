"""CLI behavior of the pi reader against disposable native records."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name("sessions.py")
STAMP = "2026-11-24T12:00:00Z"


class SessionsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pi sessions '")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.sessions = self.root / "records"
        self.sessions.mkdir()
        self.file = self.write_session("parent.jsonl", "parent", [
            self.message("request", None, "user", "Why\ndensity instead of spacing?"),
            self.message("reply", "request", "assistant", [{"type": "text", "text": "Density is shared."}]),
            self.message("system", "reply", "system", "SYSTEM_ONLY density"),
            self.message("tool", "system", "toolResult", [{"type": "text", "text": "TOOL_ONLY density"}]),
            {"type": "custom_message", "id": "notice", "parentId": "tool", "timestamp": STAMP,
             "customType": "probe", "content": "injected context", "display": False},
            {"type": "compaction", "id": "compact", "parentId": "notice", "timestamp": STAMP,
             "summary": "older conversation summary", "firstKeptEntryId": "request"},
            {"type": "branch_summary", "id": "branch", "parentId": "request", "timestamp": STAMP,
             "summary": "abandoned branch summary", "fromId": "compact"},
        ])

    @staticmethod
    def message(identifier, parent, role, content):
        return {"type": "message", "id": identifier, "parentId": parent, "timestamp": STAMP,
                "message": {"role": role, "content": content}}

    def write_session(self, name, identifier, entries, cwd="/project", **header):
        path = self.sessions / name
        path.parent.mkdir(parents=True, exist_ok=True)
        records = [{"type": "session", "version": 3, "id": identifier,
                    "timestamp": STAMP, "cwd": cwd, **header}, *entries]
        path.write_text("\n".join(json.dumps(record) for record in records) + "\n")
        return path

    def run_reader(self, *arguments):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("PI_")}
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, arguments)], cwd=self.root,
                              env=environment, capture_output=True, text=True)

    def successful_rows(self, *arguments):
        result = self.run_reader(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_inventory_uses_headers_in_nested_files_and_omits_artifact_copies(self):
        child = self.write_session("nested/session.jsonl", "child", [], cwd="/worktree", parentSession=str(self.file))
        self.write_session("subagent-artifacts/copy.jsonl", "copy", [])

        rows = self.successful_rows("list", "--sessions-dir", self.sessions)

        self.assertEqual({row["id"] for row in rows}, {"parent", "child"})
        recorded = next(row for row in rows if row["id"] == "child")
        self.assertEqual((recorded["file"], recorded["cwd"], recorded["parentSession"]),
                         (str(child), "/worktree", str(self.file)))
        narrowed = self.successful_rows("list", "--sessions-dir", self.sessions, "--cwd", "/project")
        self.assertEqual([row["id"] for row in narrowed], ["parent"])

    def test_search_decodes_text_and_reports_entry_locations_without_system_or_tool_noise(self):
        rows = self.successful_rows("search", r"why\s+density", "--file", self.file)

        self.assertEqual([(row["session_id"], row["id"], row["line"], row["role"]) for row in rows],
                         [("parent", "request", 2, "user")])
        self.assertEqual(rows[0]["file"], str(self.file))
        self.assertIn("Why\ndensity", rows[0]["text"])
        density = self.successful_rows("search", "density", "--sessions-dir", self.sessions)
        self.assertEqual([row["id"] for row in density], ["request", "reply"])

    def test_search_centres_bounded_excerpts_on_a_match_and_limits_hit_count(self):
        self.write_session("long.jsonl", "long", [
            self.message("long", None, "user", "x" * 1000 + "NEEDLE" + "y" * 1000),
            self.message("later", "long", "user", "another needle"),
        ])
        result = self.run_reader("search", "needle", "--sessions-dir", self.sessions, "--max-chars", "80", "--limit", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "long")
        self.assertIn("NEEDLE", rows[0]["text"])
        self.assertEqual(len(rows[0]["text"]), 80)
        self.assertTrue(rows[0]["truncated"])
        self.assertGreater(rows[0]["text_start"], 0)
        self.assertIn("--limit", result.stderr)

    def test_read_respects_inclusive_line_bounds_and_preserves_injected_context_and_summary_roles(self):
        rows = self.successful_rows("read", self.file, "--lines", "3-8")

        self.assertEqual([(row["id"], row["role"]) for row in rows], [
            ("reply", "assistant"), ("notice", "custom:probe"),
            ("compact", "compaction"), ("branch", "branch_summary"),
        ])
        self.assertEqual(rows[-1]["parentId"], "request")
        self.assertEqual(rows[-1]["text"], "abandoned branch summary")
        self.assertFalse(any(row["truncated"] for row in rows))

    def test_read_reports_text_truncation_and_raw_mode_exposes_native_tool_records(self):
        rows = self.successful_rows("read", self.file, "--lines", "2", "--max-chars", "5")
        self.assertEqual((rows[0]["text"], rows[0]["text_start"], rows[0]["text_chars"], rows[0]["truncated"]),
                         ("Why\nd", 0, len("Why\ndensity instead of spacing?"), True))
        raw = self.successful_rows("read", self.file, "--lines", "5", "--raw")
        self.assertEqual(raw[0]["role"], "raw")
        self.assertEqual(json.loads(raw[0]["text"])["message"]["role"], "toolResult")

    def test_an_unterminated_final_record_is_read_without_modifying_the_file(self):
        self.file.write_bytes(self.file.read_bytes().rstrip(b"\n"))
        before = hashlib.sha256(self.file.read_bytes()).digest()

        self.successful_rows("list", "--sessions-dir", self.sessions)
        rows = self.successful_rows("read", self.file, "--lines", "2-8")
        self.assertEqual(rows[-1]["id"], "branch")
        self.successful_rows("search", "density", "--file", self.file)
        self.successful_rows("runs", self.file)

        self.assertEqual(hashlib.sha256(self.file.read_bytes()).digest(), before)

    def test_runs_preserve_distinct_resume_run_ids_and_allow_exact_filtering(self):
        common = {"agent": "reviewer", "status": "complete", "sessionLabel": "Session file",
                  "sessionValue": "/sessions/child.jsonl"}
        parent = self.write_session("notices.jsonl", "notices", [
            {"type": "custom_message", "id": "finished", "parentId": None, "timestamp": STAMP,
             "customType": "subagent-notify", "content": "finished", "details": {
                 "runs": [{**common, "runId": "original"}, {**common, "runId": "resumed"}],
             }},
            {"type": "custom_message", "id": "progress", "parentId": "finished", "timestamp": STAMP,
             "customType": "other-extension", "content": "progress", "details": {
                 "runs": [{**common, "runId": "unrelated"}],
             }},
        ])

        rows = self.successful_rows("runs", parent)
        self.assertEqual([(row["runId"], row["sessionValue"]) for row in rows],
                         [("original", common["sessionValue"]), ("resumed", common["sessionValue"])])
        selected = self.successful_rows("runs", parent, "--run-id", "resumed")
        self.assertEqual([(row["runId"], row["id"], row["line"]) for row in selected], [("resumed", "finished", 2)])

    def test_malformed_records_make_only_the_read_scope_partial_and_keep_other_evidence(self):
        with self.file.open("a") as stream:
            stream.write('{"type":')
        bounded = self.successful_rows("read", self.file, "--lines", "2")
        self.assertEqual([row["id"] for row in bounded], ["request"])

        result = self.run_reader("read", self.file, "--lines", "2-9")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{self.file}:9:", result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[0])["id"], "request")

    def test_surrogate_text_is_emitted_as_valid_json_without_losing_later_records(self):
        source = self.write_session("surrogate.jsonl", "surrogate", [
            self.message("surrogate", None, "user", "before\ud800after"),
            self.message("later", "surrogate", "user", "later request"),
        ])

        rows = self.successful_rows("read", source, "--lines", "2-3")

        self.assertEqual([(row["id"], row["text"]) for row in rows],
                         [("surrogate", "before\ud800after"), ("later", "later request")])

    def test_invalid_dialogue_shapes_are_partial_without_hiding_later_records_or_raw_data(self):
        for invalid in ({"message": None}, {"message": {"role": "user", "content": ["not a content block"]}},
                        {"type": "compaction", "summary": None}, {"type": "branch_summary", "summary": 42}):
            with self.subTest(record=invalid):
                original = {"type": "message", "id": "invalid", "parentId": "before", "timestamp": STAMP, **invalid}
                source = self.write_session("invalid.jsonl", "invalid", [
                    self.message("before", None, "user", "before"), original,
                    self.message("after", "invalid", "user", "after"),
                ])
                result = self.run_reader("read", source, "--lines", "2-4")

                self.assertEqual(result.returncode, 1)
                self.assertIn(f"{source}:3:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual([json.loads(line)["id"] for line in result.stdout.splitlines()], ["before", "after"])
                raw = self.successful_rows("read", source, "--lines", "3", "--raw")
                self.assertEqual(json.loads(raw[0]["text"]), original)

    def test_invalid_completion_shapes_are_partial_without_hiding_other_runs(self):
        for details, expected in ((None, ["after"]), ({"runs": "invalid"}, ["after"]),
                                  ({"runs": [None, {"runId": "inside"}]}, ["inside", "after"])):
            with self.subTest(details=details):
                source = self.write_session("bad-notice.jsonl", "bad-notice", [
                    {"type": "custom_message", "id": "bad", "parentId": None, "timestamp": STAMP,
                     "customType": "subagent-notify", "details": details},
                    {"type": "custom_message", "id": "good", "parentId": "bad", "timestamp": STAMP,
                     "customType": "subagent-notify", "details": {"runs": [{"runId": "after"}]}},
                ])
                result = self.run_reader("runs", source)

                self.assertEqual(result.returncode, 1)
                self.assertIn(f"{source}:2:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual([json.loads(line)["runId"] for line in result.stdout.splitlines()], expected)

    def test_explicit_foreign_files_are_reported_instead_of_misread_as_native_sessions(self):
        foreign = self.sessions / "events.jsonl"
        foreign.write_text(json.dumps({"type": "message_end", "message": {"role": "assistant", "content": "foreign"}}) + "\n")

        result = self.run_reader("read", foreign, "--lines", "1")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("native pi session header", result.stderr)
        inventory = self.successful_rows("list", "--sessions-dir", self.sessions)
        self.assertEqual([row["id"] for row in inventory], ["parent"])

    def test_invalid_cli_scopes_fail_with_actionable_errors(self):
        for arguments, diagnostic in [
            (("list", "--sessions-dir", self.root / "missing"), "Session directory not found"),
            (("read", self.file, "--lines", "8-2"), "inclusive line range"),
            (("search", "[", "--file", self.file), "Invalid regex"),
        ]:
            with self.subTest(arguments=arguments):
                result = self.run_reader(*arguments)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
