#!/usr/bin/env python3
"""Collect a local day's Copilot CLI sessions and AI credit usage from the session store."""

import argparse
from contextlib import closing
from datetime import date, datetime
import json
from pathlib import Path
import sqlite3
import sys

REQUEST_CHARS = 200
REPLY_CHARS = 600
TOP_USAGE_SESSIONS = 3
SESSION_COST_SCRIPTS = Path(__file__).resolve().parents[5] / "copilot" / "skills" / "session-cost" / "scripts"


def connect(database):
    return closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True))


def session_activity(database, day, excluded):
    sessions = {}
    with connect(database) as db:
        rows = db.execute(
            """
            SELECT s.id, s.cwd, s.repository, s.branch, s.summary,
                   datetime(t.timestamp, 'localtime'), t.user_message, t.assistant_response
            FROM turns t JOIN sessions s ON s.id = t.session_id
            WHERE date(t.timestamp, 'localtime') = ? AND s.id != ?
            ORDER BY julianday(t.timestamp)
            """,
            (day.isoformat(), excluded),
        )
        for identifier, cwd, repository, branch, summary, timestamp, request, reply in rows:
            session = sessions.setdefault(identifier, {
                "id": identifier, "cwd": cwd, "repository": repository,
                "branch": branch, "summary": summary, "turns": 0,
                "first": timestamp, "last": timestamp, "interaction_windows": set(),
                "requests": [], "last_reply": None,
            })
            session["turns"] += 1
            session["last"] = timestamp
            session["requests"].append((request or "")[:REQUEST_CHARS])
            if reply:
                session["last_reply"] = reply[:REPLY_CHARS]
            moment = datetime.fromisoformat(timestamp)
            session["interaction_windows"].add(
                moment.replace(minute=moment.minute // 30 * 30, second=0, microsecond=0).isoformat()
            )
    for session in sessions.values():
        session["interaction_windows"] = sorted(session["interaction_windows"])
    return list(sessions.values())


def usage_activity(database, day, excluded):
    """The day's AI credit spend, with avoidable-cost flags for its costliest sessions."""
    sys.path.insert(0, str(SESSION_COST_SCRIPTS))
    try:
        import session_cost
    finally:
        sys.path.remove(str(SESSION_COST_SCRIPTS))
    with connect(database) as db:
        db.row_factory = sqlite3.Row
        calls = db.execute(
            """
            SELECT session_id, turn_index, agent_id, model, input_tokens, cache_write_tokens,
                   total_nano_aiu, duration_ms, created_at
            FROM assistant_usage_events
            WHERE date(created_at, 'localtime') = ? AND session_id != ?
            ORDER BY created_at
            """,
            (day.isoformat(), excluded),
        ).fetchall()
        by_session = {}
        for call in calls:
            by_session.setdefault(call["session_id"], []).append(call)
        costliest = sorted(
            by_session, key=lambda identifier: -sum(c["total_nano_aiu"] for c in by_session[identifier]),
        )[:TOP_USAGE_SESSIONS]
        top_sessions = []
        for identifier in costliest:
            session_calls = by_session[identifier]
            branch, summary = db.execute(
                "SELECT branch, summary FROM sessions WHERE id = ?", (identifier,),
            ).fetchone() or (None, None)
            checkpoints = [row[0] for row in db.execute(
                "SELECT created_at FROM checkpoints WHERE session_id = ? "
                "AND date(created_at, 'localtime') = ?", (identifier, day.isoformat()),
            )]
            flags = session_cost.find_flags(
                session_calls, session_cost.load_agents(identifier), checkpoints,
            )
            top_sessions.append({
                "id": identifier, "branch": branch, "summary": summary,
                "aiu": session_cost.aiu(sum(c["total_nano_aiu"] for c in session_calls)),
                "flags": [
                    {"kind": flag["kind"], "aiu": session_cost.aiu(flag["nano"]), "detail": flag["detail"]}
                    for flag in flags
                ],
            })
    by_model = {}
    for call in calls:
        by_model[call["model"]] = by_model.get(call["model"], 0) + call["total_nano_aiu"]
    main_nano = sum(c["total_nano_aiu"] for c in calls if not c["agent_id"])
    total_nano = sum(by_model.values())
    return {
        "unit": "AIU",
        "total": session_cost.aiu(total_nano),
        "main": session_cost.aiu(main_nano),
        "subagent": session_cost.aiu(total_nano - main_nano),
        "by_model": {model: session_cost.aiu(nano) for model, nano in sorted(by_model.items(), key=lambda kv: -kv[1])},
        "sessions": len(by_session),
        "top_sessions": top_sessions,
    }


def collect(day, database, excluded):
    evidence = {
        "source": "copilot.sessions", "date": day.isoformat(),
        "collected_at": datetime.now().astimezone().isoformat(),
        "status": "complete", "warnings": [], "data": {},
    }
    for name, gather, fallback in (
        ("sessions", lambda: session_activity(database, day, excluded), []),
        ("usage", lambda: usage_activity(database, day, excluded), None),
    ):
        try:
            evidence["data"][name] = gather()
        except (OSError, sqlite3.Error, ValueError, ImportError) as error:
            evidence["data"][name] = fallback
            evidence["warnings"].append(f"{name}: {error}")
            evidence["status"] = "partial"
    return evidence


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Collect a local day's Copilot CLI sessions and AIU usage from the session store, "
            "read-only. Write the evidence JSON to --output and print a one-line summary. "
            "Exit 0 for complete collection, 1 for partial evidence."
        ),
    )
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--exclude-session", default="", help="Current session ID, still accruing")
    parser.add_argument("--db", type=Path, default=Path.home() / ".copilot/session-store.db")
    parser.add_argument("--output", type=Path, required=True, help="Evidence JSON file")
    arguments = parser.parse_args()
    evidence = collect(arguments.date, arguments.db, arguments.exclude_session)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(arguments.output), "status": evidence["status"],
        "sessions": len(evidence["data"]["sessions"]), "warnings": evidence["warnings"],
    }))
    return 0 if evidence["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
