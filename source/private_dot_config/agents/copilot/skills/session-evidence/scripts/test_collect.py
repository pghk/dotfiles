#!/usr/bin/env python3
"""Behavioral tests for the Copilot session collector against disposable session stores."""

from contextlib import closing
from datetime import date
import os
from pathlib import Path
import sqlite3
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
        self.directory = Path(temporary.name).resolve()
        environment = patch.dict(os.environ, {"TZ": "America/New_York"})
        environment.start()
        self.addCleanup(time.tzset)
        self.addCleanup(environment.stop)
        time.tzset()

    def database(self, cwd):
        path = self.directory / "sessions.db"
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(
                "CREATE TABLE sessions (id TEXT, cwd TEXT, repository TEXT, branch TEXT, summary TEXT);"
                "CREATE TABLE turns (session_id TEXT, timestamp TEXT, user_message TEXT, assistant_response TEXT);"
            )
            db.execute("INSERT INTO sessions VALUES ('work', ?, 'repo', 'RAV-123/dev', 'work')", (str(cwd),))
            db.execute("INSERT INTO sessions VALUES ('self', ?, '', '', 'punch-out')", (str(cwd),))
            db.executemany("INSERT INTO turns VALUES (?, ?, ?, ?)", [
                ("work", "2026-10-28T03:59:59Z", "earlier", "earlier reply"),
                ("work", "2026-10-28T04:00:00Z", "first request", "first reply"),
                ("work", "2026-10-28T14:35:05Z", "x" * 300, "y" * 900),
                ("work", "2026-10-28T14:45:20Z", "last request", None),
                ("work", "2026-10-29T04:00:00Z", "tomorrow", "tomorrow reply"),
                ("self", "2026-10-28T14:00:00Z", "self", "self reply"),
            ])
        return path


    def test_sessions_use_days_turns_and_interaction_windows_not_whole_session_lifetime(self):
        sessions = collect.session_activity(self.database(self.directory), DAY, "self")

        self.assertEqual([session["id"] for session in sessions], ["work"])
        self.assertEqual(sessions[0]["turns"], 3)
        self.assertEqual(sessions[0]["first"], "2026-10-28 00:00:00")
        self.assertEqual(sessions[0]["last"], "2026-10-28 10:45:20")
        self.assertEqual(sessions[0]["interaction_windows"], [
            "2026-10-28T00:00:00", "2026-10-28T10:30:00",
        ])


    def test_sessions_carry_bounded_requests_and_the_last_reply_of_the_day(self):
        session = collect.session_activity(self.database(self.directory), DAY, "self")[0]

        self.assertEqual(session["requests"], ["first request", "x" * 200, "last request"])
        self.assertEqual(session["last_reply"], "y" * 600)


    def test_usage_counts_only_the_days_calls_and_flags_cache_rewrites_after_idle_gaps(self):
        path = self.directory / "usage.db"
        columns = "(session_id, turn_index, agent_id, model, input_tokens, cache_write_tokens, total_nano_aiu, duration_ms, created_at)"
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(
                "CREATE TABLE sessions (id TEXT, branch TEXT, summary TEXT);"
                "CREATE TABLE checkpoints (session_id TEXT, created_at TEXT);"
                f"CREATE TABLE assistant_usage_events {columns};"
            )
            db.execute("INSERT INTO sessions VALUES ('work', 'RAV-123/dev', 'work summary')")
            db.executemany(f"INSERT INTO assistant_usage_events {columns} VALUES (?, 1, ?, ?, 1000, ?, ?, 1000, ?)", [
                ("work", None, "claude-sonnet-5.5", 0, 2e9, "2026-10-28T14:00:00Z"),
                ("work", None, "claude-sonnet-5.5", 150000, 3e9, "2026-10-28T14:30:00Z"),
                ("work", "sub", "gpt-5.3-codex", 0, 1e9, "2026-10-28T14:31:00Z"),
                ("work", None, "claude-sonnet-5.5", 0, 50e9, "2026-10-28T03:59:59Z"),
                ("work", None, "claude-sonnet-5.5", 0, 50e9, "2026-10-29T04:00:00Z"),
                ("self", None, "claude-sonnet-5.5", 0, 50e9, "2026-10-28T14:00:00Z"),
            ])

        usage = collect.usage_activity(path, DAY, "self")

        self.assertEqual(
            (usage["total"], usage["main"], usage["subagent"]), (6, 5, 1),
        )
        self.assertEqual(usage["by_model"], {"claude-sonnet-5.5": 5, "gpt-5.3-codex": 1})
        session = usage["top_sessions"][0]
        self.assertEqual((session["id"], session["branch"], session["aiu"]), ("work", "RAV-123/dev", 6))
        self.assertEqual([(f["kind"], f["aiu"]) for f in session["flags"]], [("idle_cache_rewrite", 3)])


    def test_unreadable_store_is_partial_evidence_not_a_clean_bill_of_health(self):
        evidence = collect.collect(DAY, self.directory / "missing.db", "")

        self.assertEqual(evidence["status"], "partial")
        self.assertEqual(
            [warning.split(":")[0] for warning in evidence["warnings"]], ["sessions", "usage"],
        )
        self.assertEqual(evidence["data"], {"sessions": [], "usage": None})


if __name__ == "__main__":
    unittest.main()
