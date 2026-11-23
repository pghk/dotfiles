"""The envelope shared by the punch-out collectors.

Each collector writes `{source, date, collected_at, status, warnings, data}` to its
`--output` file and prints a one-line summary. `status` is `complete` or `partial`;
`partial` collectors exit 1 and name the coverage they lack in `warnings`.
"""

from datetime import datetime
import json
import os
import subprocess


def run(*arguments):
    return subprocess.run(
        arguments, check=True, capture_output=True, text=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    ).stdout


def new(source, day, data):
    return {
        "source": source, "date": day.isoformat(),
        "collected_at": datetime.now().astimezone().isoformat(),
        "status": "complete", "warnings": [], "data": data,
    }


def warn(evidence, message):
    evidence["status"] = "partial"
    evidence["warnings"].append(message)


def write(evidence, output, **summary):
    """Write the evidence file, print its summary, and return the exit status."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output), "status": evidence["status"], **summary,
        "warnings": evidence["warnings"],
    }))
    return 0 if evidence["status"] == "complete" else 1
