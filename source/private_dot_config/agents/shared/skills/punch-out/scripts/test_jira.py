#!/usr/bin/env python3
"""Jira collection against canned `jira activity` output."""

from datetime import date
import subprocess
import unittest
from unittest.mock import patch

import jira


class JiraTests(unittest.TestCase):
    def test_activity_is_collected_whole_for_today(self):
        output = "\n".join(f"line {number}" for number in range(200))
        with patch("jira.evidence.run", return_value=output):
            result = jira.collect(date.today())

        self.assertEqual(result["data"]["activity"], output)
        self.assertEqual(result["status"], "complete")

    def test_other_days_are_unknown_coverage_without_calling_jira(self):
        with patch("jira.evidence.run") as run:
            result = jira.collect(date(2026, 10, 28))

        run.assert_not_called()
        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["data"]["activity"])

    def test_a_failing_jira_cli_is_partial_evidence(self):
        with patch("jira.evidence.run", side_effect=subprocess.CalledProcessError(1, "jira")):
            result = jira.collect(date.today())

        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["data"]["activity"])


if __name__ == "__main__":
    unittest.main()
