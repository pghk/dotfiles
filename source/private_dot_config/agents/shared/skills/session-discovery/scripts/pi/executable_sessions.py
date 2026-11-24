#!/usr/bin/env python3
"""Read native pi sessions using Python's standard library, independently of pi."""

import argparse
from itertools import islice
import json
from pathlib import Path
import re
import sys


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return value


def line_range(text):
    first, separator, last = text.partition("-")
    try:
        start, end = int(first), int(last if separator else first)
        if start < 1 or end < start:
            raise ValueError
        return start, end
    except ValueError:
        raise argparse.ArgumentTypeError("Expected an inclusive line range A-B or N, starting at 1")


def regex(text):
    try:
        return re.compile(text, re.IGNORECASE)
    except re.error as error:
        raise argparse.ArgumentTypeError(f"Invalid regex: {error}")


def records(path, warnings, first=1, last=None):
    try:
        with path.open(encoding="utf-8-sig") as stream:
            for number, line in enumerate(islice(stream, first - 1, last), first):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    if not isinstance(entry, dict):
                        raise ValueError("Expected a JSON object")
                except ValueError as error:
                    warnings.append(f"{path}:{number}: {error}")
                    continue
                yield number, entry
    except (OSError, UnicodeError) as error:
        warnings.append(f"{path}: {error}")


def header(path, warnings, required=True):
    initial_warnings = len(warnings)
    first = next(records(path, warnings, last=1), None)
    if first is not None:
        entry = first[1]
        if entry.get("type") == "session" and isinstance(entry.get("id"), str):
            return entry
    if len(warnings) == initial_warnings and (required or first is None):
        warnings.append(f"{path}: Expected a native pi session header on line 1")
    return None


def session_files(arguments):
    if getattr(arguments, "file", None) is not None:
        yield arguments.file
    else:
        for path in sorted(arguments.sessions_dir.rglob("*.jsonl")):
            if "subagent-artifacts" not in path.relative_to(arguments.sessions_dir).parts:
                yield path


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content or [] if part.get("type") == "text")


def dialogue(entry):
    kind = entry.get("type")
    message = entry.get("message", {})
    if kind == "message" and message.get("role") in ("user", "assistant"):
        return message["role"], text_of(message.get("content"))
    if kind == "custom_message":
        return f"custom:{entry.get('customType')}", text_of(entry.get("content"))
    if kind in ("compaction", "branch_summary"):
        summary = entry.get("summary")
        if not isinstance(summary, str):
            raise TypeError("Expected summary text to be a string")
        return kind, summary
    return None


def location(path, session, number, entry):
    return {"file": str(path), "session_id": session["id"], "line": number,
            "id": entry.get("id"), "parentId": entry.get("parentId"),
            "timestamp": entry.get("timestamp"), "type": entry.get("type")}


def preview(path, session, number, entry, role, text, width, start=0):
    return {**location(path, session, number, entry), "role": role,
            "text": text[start:start + width], "text_start": start, "text_chars": len(text),
            "truncated": start > 0 or start + width < len(text)}


def emit(record):
    print(json.dumps(record))


def list_sessions(arguments, warnings):
    for path in session_files(arguments):
        session = header(path, warnings, required=False)
        if session is None or (arguments.cwd and session.get("cwd") != arguments.cwd):
            continue
        emit({"file": str(path), "bytes": path.stat().st_size,
              **{key: session.get(key) for key in ("id", "version", "timestamp", "cwd", "parentSession")}})


def search(arguments, warnings):
    hits = 0
    for path in session_files(arguments):
        session = header(path, warnings, required=arguments.file is not None)
        if session is None or (arguments.cwd and session.get("cwd") != arguments.cwd):
            continue
        for number, entry in records(path, warnings, first=2):
            try:
                projected = dialogue(entry)
            except (AttributeError, TypeError) as error:
                warnings.append(f"{path}:{number}: Invalid conversation content: {error}")
                continue
            if projected is None:
                continue
            role, text = projected
            match = arguments.pattern.search(text)
            if match is None:
                continue
            start = max(0, match.start() - arguments.max_chars // 2)
            emit(preview(path, session, number, entry, role, text, arguments.max_chars, start))
            hits += 1
            if hits == arguments.limit:
                print(f"Search stopped at --limit {arguments.limit}; narrow the scope or increase the limit.", file=sys.stderr)
                return


def read_window(arguments, warnings):
    session = header(arguments.file, warnings)
    if session is None:
        return
    for number, entry in records(arguments.file, warnings, *arguments.lines):
        try:
            if arguments.raw:
                projected = ("raw", json.dumps(entry, ensure_ascii=False))
            else:
                projected = dialogue(entry)
        except (AttributeError, TypeError) as error:
            warnings.append(f"{arguments.file}:{number}: Invalid conversation content: {error}")
            continue
        if projected is not None:
            role, text = projected
            if text:
                emit(preview(arguments.file, session, number, entry, role, text, arguments.max_chars))


def runs(arguments, warnings):
    session = header(arguments.file, warnings)
    if session is None:
        return
    for number, entry in records(arguments.file, warnings, first=2):
        if entry.get("type") != "custom_message" or entry.get("customType") != "subagent-notify":
            continue
        details = entry.get("details", {})
        if not isinstance(details, dict) or not isinstance(details.get("runs", []), list):
            warnings.append(f"{arguments.file}:{number}: Expected completion details with a runs array")
            continue
        for run in details.get("runs", []):
            if not isinstance(run, dict):
                warnings.append(f"{arguments.file}:{number}: Expected a completion run object")
                continue
            if arguments.run_id and run.get("runId") != arguments.run_id:
                continue
            emit({**location(arguments.file, session, number, entry),
                  **{key: run.get(key) for key in ("runId", "agent", "status", "asyncDir", "sessionLabel", "sessionValue")}})


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "JSONL on stdout; diagnostics on stderr. Exit 0: scoped query succeeded (possibly empty); "
        "1: partial/unreadable records; 2: invalid arguments. Paths are explicit; "
        "no pi environment, packages, runtime tools or credentials are required."))
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="Inventory headers, including nested native sessions")
    listing.add_argument("--sessions-dir", type=Path, required=True)
    listing.add_argument("--cwd", help="Exact recorded cwd; omitting it includes every cwd")
    listing.set_defaults(execute=list_sessions)
    searching = commands.add_parser("search", help="Search decoded dialogue, injected context and summaries")
    searching.add_argument("pattern", type=regex, help="Case-insensitive Python regex")
    scope = searching.add_mutually_exclusive_group(required=True)
    scope.add_argument("--sessions-dir", type=Path)
    scope.add_argument("--file", type=Path)
    searching.add_argument("--cwd", help="Exact recorded cwd")
    searching.add_argument("--limit", type=positive, default=20, help="Maximum hits (default: 20)")
    searching.add_argument("--max-chars", type=positive, default=600, help="Characters per hit (default: 600)")
    searching.set_defaults(execute=search)
    reading = commands.add_parser("read", help="Read an inclusive physical-line window")
    reading.add_argument("file", type=Path)
    reading.add_argument("--lines", type=line_range, required=True, metavar="A-B")
    reading.add_argument("--max-chars", type=positive, default=6000, help="Characters per entry (default: 6000)")
    reading.add_argument("--raw", action="store_true", help="Preview serialized native records, including tool/system/state entries")
    reading.set_defaults(execute=read_window)
    completions = commands.add_parser("runs", help="Locate delegated runs from recorded completion notices")
    completions.add_argument("file", type=Path)
    completions.add_argument("--run-id", help="Exact run ID; omitting it includes every recorded completion")
    completions.set_defaults(execute=runs)
    arguments = parser.parse_args()
    for name in ("file", "sessions_dir"):
        value = getattr(arguments, name, None)
        if value is not None:
            setattr(arguments, name, value.expanduser().resolve())
    directory = getattr(arguments, "sessions_dir", None)
    if directory is not None and not directory.is_dir():
        parser.error(f"Session directory not found: {directory}. Pass --sessions-dir <existing directory>.")
    warnings = []
    try:
        arguments.execute(arguments, warnings)
    except (OSError, UnicodeError) as error:
        warnings.append(str(error))
    for warning in warnings:
        print(warning, file=sys.stderr)
    return 1 if warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
