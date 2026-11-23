#!/usr/bin/env python3
"""Collect the user's Jira activity for the current day through the jira CLI."""

import argparse
from datetime import date
from pathlib import Path
import subprocess

import evidence


def collect(day):
    result = evidence.new("jira.activity", day, {"activity": None})
    if day != date.today():
        evidence.warn(result, "jira: activity covers only the current day, so coverage of this date is unknown")
        return result
    try:
        result["data"]["activity"] = evidence.run("jira", "activity")
    except (OSError, subprocess.CalledProcessError) as error:
        evidence.warn(result, f"jira: {error}")
    return result


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Collect `jira activity` output: the user's own field changes and comments, "
            "grouped by issue. It covers only the current day. Write the evidence JSON to "
            "--output. Exit 0 for complete collection, 1 for partial evidence."
        ),
    )
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output", type=Path, required=True, help="Evidence JSON file")
    arguments = parser.parse_args()
    return evidence.write(collect(arguments.date), arguments.output)


if __name__ == "__main__":
    raise SystemExit(main())
