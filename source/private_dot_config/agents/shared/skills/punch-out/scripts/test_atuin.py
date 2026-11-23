#!/usr/bin/env python3
"""Atuin collection against canned `atuin search` output."""

from datetime import date
import subprocess
import unittest
from unittest.mock import patch

import atuin

DAY = date(2026, 10, 28)


class AtuinTests(unittest.TestCase):
    def test_collection_pages_without_losing_repeated_paths_and_scopes_the_local_day(self):
        record = "2026-10-28 09:00:00\t/work/project\0"
        with patch("atuin.evidence.run", side_effect=[
            record * 1000,
            "2026-10-28 10:00:00\t/work/other\0"
            "2026-10-29 00:00:00\t/work/tomorrow\0",
        ]):
            result = atuin.collect(DAY)

        self.assertEqual(len(result["data"]["records"]), 1001)
        self.assertEqual(result["data"]["paths"], ["/work/other", "/work/project"])
        self.assertEqual(result["status"], "complete")

    def test_an_unavailable_history_is_partial_evidence(self):
        with patch("atuin.evidence.run", side_effect=subprocess.CalledProcessError(1, "atuin")):
            result = atuin.collect(DAY)

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["data"], {"records": [], "paths": []})


if __name__ == "__main__":
    unittest.main()
