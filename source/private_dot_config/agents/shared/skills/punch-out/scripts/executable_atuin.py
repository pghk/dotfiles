#!/usr/bin/env python3
"""Collect the directories a local day's shell commands ran in, from Atuin history."""

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path
import subprocess

import evidence


def activity(day):
    records = []
    offset = 0
    while True:
        output = evidence.run(
            "atuin", "search", "--after", f"{day - timedelta(days=1)} 23:59:59",
            "--before", f"{day + timedelta(days=1)} 00:00:00",
            "--timezone", "local", "--filter-mode", "host", "--include-duplicates",
            "--format", "{time}\t{directory}", "--print0",
            "--limit", "1000", "--offset", str(offset),
        )
        page = [record for record in output.split("\0") if record]
        for record in page:
            timestamp, path = record.split("\t", 1)
            if datetime.fromisoformat(timestamp).date() == day:
                records.append({"time": timestamp, "path": path})
        if len(page) < 1000:
            return sorted(records, key=lambda record: record["time"])
        offset += len(page)


def collect(day):
    result = evidence.new("atuin.shell", day, {"records": [], "paths": []})
    try:
        records = activity(day)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        evidence.warn(result, f"shell: {error}")
        return result
    result["data"] = {"records": records, "paths": sorted({record["path"] for record in records})}
    return result


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Collect the directories a local day's shell commands ran in from this host's Atuin "
            "history. Write the evidence JSON to --output; `data.paths` lists each directory once. "
            "Exit 0 for complete collection, 1 for partial evidence."
        ),
    )
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output", type=Path, required=True, help="Evidence JSON file")
    arguments = parser.parse_args()
    result = collect(arguments.date)
    return evidence.write(result, arguments.output, shell_records=len(result["data"]["records"]))


if __name__ == "__main__":
    raise SystemExit(main())
