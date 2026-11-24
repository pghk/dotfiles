#!/usr/bin/env python3
"""Behavioral tests for the pi session collector against disposable session files."""

from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import collect

DAY = date(2026, 10, 28)


class SessionEvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        environment = patch.dict(os.environ, {"TZ": "America/New_York"})
        environment.start()
        self.addCleanup(time.tzset)
        self.addCleanup(environment.stop)
        time.tzset()

    def session(self, identifier, entries, name=None, parent=None, cwd="/work/project", started="2026-10-28T13:00:00Z"):
        header = {"type": "session", "id": identifier, "timestamp": started, "cwd": cwd}
        if parent:
            header["parentSession"] = str(parent)
        lines = [header]
        if name:
            lines.append({"type": "session_info", "id": f"{identifier}-info", "timestamp": started, "name": name})
        lines += entries
        path = self.root / "--work-project--" / f"{started}_{identifier}.jsonl"
        path.parent.mkdir(exist_ok=True)
        path.write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
        return path

    @staticmethod
    def user(entry_id, timestamp, text):
        return {"type": "message", "id": entry_id, "timestamp": timestamp,
                "message": {"role": "user", "content": [{"type": "text", "text": text}]}}

    @staticmethod
    def assistant(entry_id, timestamp, text, cost, model="claude-sonnet-5.5"):
        return {"type": "message", "id": entry_id, "timestamp": timestamp, "message": {
            "role": "assistant", "provider": "github-copilot", "model": model,
            "content": [{"type": "text", "text": text}], "usage": {"cost": {"total": cost}},
        }}

    def collect(self, excluded=None, day=DAY):
        return collect.collect(day, self.root, excluded)

    def test_sessions_use_the_days_messages_and_interaction_windows_not_the_whole_session(self):
        self.session("work", [
            self.user("a", "2026-10-28T03:59:59Z", "earlier"),
            self.user("b", "2026-10-28T04:00:00Z", "first request"),
            self.assistant("c", "2026-10-28T04:00:05Z", "first reply", 0.5),
            self.user("d", "2026-10-28T14:35:05Z", "x" * 300),
            self.assistant("e", "2026-10-28T14:35:09Z", "y" * 900, 0.25),
            self.user("f", "2026-10-29T04:00:00Z", "tomorrow"),
        ])

        data = self.collect()["data"]
        session = data["sessions"][0]

        self.assertEqual(session["turns"], 2)
        self.assertEqual(session["requests"], ["first request", "x" * 200])
        self.assertEqual(session["last_reply"], "y" * 600)
        self.assertEqual((session["first"], session["last"]), ("2026-10-28 00:00:00", "2026-10-28 10:35:09"))
        self.assertEqual(session["interaction_windows"], ["2026-10-28T00:00:00", "2026-10-28T10:30:00"])
        self.assertEqual(data["usage"]["total"], 0.75)

    def test_a_fork_does_not_repeat_the_history_it_inherited_from_its_parent(self):
        inherited = [self.user("a", "2026-10-28T14:00:00Z", "parent request"),
                     self.assistant("b", "2026-10-28T14:00:05Z", "parent reply", 1.0)]
        parent = self.session("parent", inherited)
        self.session(
            "fork", inherited + [self.assistant("c", "2026-10-28T14:10:00Z", "fork reply", 0.5)],
            name="subagent-oracle-1", parent=parent, started="2026-10-28T14:09:00Z",
        )

        data = self.collect()["data"]
        by_id = {session["id"]: session for session in data["sessions"]}

        self.assertEqual(by_id["parent"]["turns"], 1)
        self.assertEqual(by_id["fork"]["turns"], 0)
        self.assertEqual(by_id["fork"]["last_reply"], "fork reply")
        self.assertEqual(
            (data["usage"]["total"], data["usage"]["main"], data["usage"]["subagent"]), (1.5, 1.0, 0.5),
        )

    def test_the_current_session_and_sessions_forked_from_it_are_excluded(self):
        current = self.session("current", [self.user("a", "2026-10-28T14:00:00Z", "now")])
        child = self.session("child", [self.user("b", "2026-10-28T14:05:00Z", "child")], parent=current)
        self.session("grandchild", [self.user("c", "2026-10-28T14:06:00Z", "grandchild")], parent=child)
        self.session("other", [self.user("d", "2026-10-28T14:07:00Z", "other")])

        sessions = self.collect("current")["data"]["sessions"]

        self.assertEqual([session["id"] for session in sessions], ["other"])

    def test_todays_collection_with_an_unidentified_current_session_is_partial(self):
        for excluded in (None, "unknown-id"):
            with self.subTest(excluded=excluded), patch("collect.date") as today:
                today.today.return_value = DAY
                evidence = collect.collect(DAY, self.root, excluded)

                self.assertEqual(evidence["status"], "partial")
                self.assertIn("current session", evidence["warnings"][0])

    def test_cli_distinguishes_an_unidentified_session_from_an_explicit_empty_exclusion(self):
        environment = os.environ.copy()
        environment.pop("PI_SESSION_ID", None)
        command = [sys.executable, collect.__file__, "--sessions-dir", str(self.root),
                   "--output", str(self.root / "evidence.json")]
        for flags, expected_exit, expected_status in (([], 1, "partial"), (["--exclude-session", ""], 0, "complete")):
            with self.subTest(flags=flags):
                result = subprocess.run(command + flags, env=environment, capture_output=True, text=True)

                self.assertEqual(result.returncode, expected_exit, result.stderr)
                evidence = json.loads((self.root / "evidence.json").read_text())
                self.assertEqual(evidence["status"], expected_status)

    def test_an_explicit_empty_exclusion_collects_other_harness_activity_without_a_warning(self):
        self.session("work", [self.user("a", "2026-10-28T14:00:00Z", "request")])
        with patch("collect.date") as today:
            today.today.return_value = DAY
            evidence = collect.collect(DAY, self.root, "")

        self.assertEqual(evidence["status"], "complete")
        self.assertEqual([session["id"] for session in evidence["data"]["sessions"]], ["work"])
        self.assertEqual(evidence["warnings"], [])

    def test_a_missing_sessions_directory_is_partial_evidence(self):
        evidence = collect.collect(DAY, self.root / "missing", "")

        self.assertEqual(evidence["status"], "partial")
        self.assertEqual(evidence["data"], {"sessions": [], "usage": None})


if __name__ == "__main__":
    unittest.main()
