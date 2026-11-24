#!/usr/bin/env python3
"""Collect a local day's pi sessions and their estimated model spend from pi's session files."""

import argparse
from datetime import date, datetime, time, timedelta
import json
import os
from pathlib import Path

REQUEST_CHARS = 200
REPLY_CHARS = 600
TOP_USAGE_SESSIONS = 3


def sessions_root():
    agent_dir = os.environ.get("PI_CODING_AGENT_DIR") or Path.home() / ".config/pi"
    return Path(agent_dir).expanduser() / "sessions"


def read_entries(path):
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def text_of(message):
    content = message.get("content")
    if isinstance(content, str):
        return content
    return " ".join(
        part.get("text", "") for part in content or [] if part.get("type") == "text"
    )


def local(timestamp):
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone()


def load_sessions(root, start):
    """Session files touched since `start`, oldest first, with their entries."""
    sessions = []
    for path in root.glob("**/*.jsonl"):
        if "subagent-artifacts" in path.parts or path.stat().st_mtime < start.timestamp():
            continue
        entries = read_entries(path)
        header = next((entry for entry in entries if entry.get("type") == "session"), None)
        if header is None:
            continue
        name = next((entry.get("name") for entry in entries if entry.get("type") == "session_info"), None)
        sessions.append({
            "id": header["id"], "path": path, "cwd": header.get("cwd"), "name": name,
            "started": header["timestamp"], "entries": entries,
            "parent": Path(header["parentSession"]) if header.get("parentSession") else None,
            "kind": "subagent" if (name or "").startswith("subagent-") else "main",
        })
    return sorted(sessions, key=lambda session: session["started"])


def excluded_paths(sessions, excluded):
    """The excluded session's file and the files of sessions forked from it, directly or not."""
    paths = {session["path"] for session in sessions if session["id"] == excluded}
    grew = True
    while grew:
        grew = False
        for session in sessions:
            if session["parent"] in paths and session["path"] not in paths:
                paths.add(session["path"])
                grew = True
    return paths


def attribute(sessions, skipped):
    """Each message entry belongs to the oldest session file holding it, since a fork repeats its parent's history."""
    seen = set()
    owned = {}
    for session in sessions:
        for entry in session["entries"]:
            if entry.get("type") != "message":
                continue
            key = (entry["id"], entry["timestamp"])
            if key in seen:
                continue
            seen.add(key)
            if session["path"] not in skipped:
                owned.setdefault(session["path"], []).append(entry)
    return owned


def collect_day(sessions, owned, day):
    records = []
    calls = []
    for session in sessions:
        record = {
            "id": session["id"], "cwd": session["cwd"], "name": session["name"],
            "kind": session["kind"], "transcript": str(session["path"]), "turns": 0,
            "first": None, "last": None, "interaction_windows": set(),
            "requests": [], "last_reply": None,
        }
        for entry in owned.get(session["path"], []):
            moment = local(entry["timestamp"])
            if moment.date() != day:
                continue
            message = entry["message"]
            if message["role"] == "user":
                record["turns"] += 1
                record["requests"].append(text_of(message)[:REQUEST_CHARS])
                record["interaction_windows"].add(
                    moment.replace(minute=moment.minute // 30 * 30, second=0, microsecond=0)
                    .replace(tzinfo=None).isoformat()
                )
            elif message["role"] == "assistant":
                reply = text_of(message).strip()
                if reply:
                    record["last_reply"] = reply[:REPLY_CHARS]
                cost = message.get("usage", {}).get("cost", {}).get("total")
                if cost:
                    calls.append({
                        "session": session["id"], "kind": session["kind"],
                        "model": f"{message.get('provider')}/{message.get('model')}", "cost": cost,
                    })
            else:
                continue
            stamp = moment.replace(tzinfo=None).isoformat(sep=" ", timespec="seconds")
            record["first"] = record["first"] or stamp
            record["last"] = stamp
        if record["first"]:
            record["interaction_windows"] = sorted(record["interaction_windows"])
            records.append(record)
    return records, calls


def usage_summary(records, calls):
    by_session = {}
    by_model = {}
    for call in calls:
        by_session[call["session"]] = by_session.get(call["session"], 0) + call["cost"]
        by_model[call["model"]] = by_model.get(call["model"], 0) + call["cost"]
    total = sum(by_model.values())
    subagent = sum(call["cost"] for call in calls if call["kind"] == "subagent")
    names = {record["id"]: record for record in records}
    costliest = sorted(by_session, key=lambda identifier: -by_session[identifier])[:TOP_USAGE_SESSIONS]
    return {
        "unit": "USD (estimated from token prices)",
        "total": round(total, 4), "main": round(total - subagent, 4), "subagent": round(subagent, 4),
        "by_model": {model: round(cost, 4) for model, cost in sorted(by_model.items(), key=lambda kv: -kv[1])},
        "sessions": len(by_session),
        "top_sessions": [
            {"id": identifier, "name": names[identifier]["name"], "cwd": names[identifier]["cwd"],
             "cost": round(by_session[identifier], 4)}
            for identifier in costliest
        ],
    }


def collect(day, root, excluded):
    start = datetime.combine(day, time.min).astimezone()
    evidence = {
        "source": "pi.sessions", "date": day.isoformat(),
        "collected_at": datetime.now().astimezone().isoformat(),
        "status": "complete", "warnings": [], "data": {"sessions": [], "usage": None},
    }
    if not root.is_dir():
        evidence["status"] = "partial"
        evidence["warnings"].append(f"sessions: {root} is not a directory")
        return evidence
    sessions = load_sessions(root, start)
    skipped = excluded_paths(sessions, excluded) if excluded else set()
    if day == date.today() and excluded != "" and not skipped:
        evidence["status"] = "partial"
        evidence["warnings"].append("sessions: the current session was not identified, so it is included")
    records, calls = collect_day(sessions, attribute(sessions, skipped), day)
    evidence["data"] = {"sessions": records, "usage": usage_summary(records, calls)}
    return evidence


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Collect a local day's pi sessions and estimated spend, read-only. Write the evidence "
            "JSON to --output and print a one-line summary. Exit 0 for complete collection, "
            "1 for partial evidence."
        ),
    )
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument(
        "--exclude-session", default=os.environ.get("PI_SESSION_ID"),
        help="Current session ID; defaults to $PI_SESSION_ID. Pass an empty string to exclude none.",
    )
    parser.add_argument("--sessions-dir", type=Path, default=sessions_root())
    parser.add_argument("--output", type=Path, required=True, help="Evidence JSON file")
    arguments = parser.parse_args()
    evidence = collect(arguments.date, arguments.sessions_dir, arguments.exclude_session)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(arguments.output), "status": evidence["status"],
        "sessions": len(evidence["data"]["sessions"]), "warnings": evidence["warnings"],
    }))
    return 0 if evidence["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
