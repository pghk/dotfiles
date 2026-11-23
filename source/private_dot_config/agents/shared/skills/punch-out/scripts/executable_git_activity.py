#!/usr/bin/env python3
"""Collect a local day's Git activity and current publication status without network access."""

import argparse
from datetime import date, datetime, time, timedelta
import os
from pathlib import Path
import re
import subprocess

import evidence


def git(root, *arguments):
    return evidence.run("git", "-C", str(root), "--no-pager", *arguments)


def repository_for(path):
    directory = Path(path).expanduser().resolve()
    if directory.is_file():
        directory = directory.parent
    try:
        root = git(directory, "rev-parse", "--show-toplevel").strip()
    except subprocess.CalledProcessError:
        try:
            source = evidence.run("chezmoi", "source-path", str(directory)).strip()
            root = git(source, "rev-parse", "--show-toplevel").strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return root, common


def issue_keys(text):
    return sorted(set(re.findall(r"(?<![A-Z0-9])[A-Z][A-Z0-9]+-\d+\b", text)))


def reflog_activity(root, start, end, reference=None):
    arguments = [reference] if reference else ["--all"]
    output = git(
        root, "reflog", "show", *arguments, "--date=iso-strict",
        f"--since={start.isoformat()}", f"--until={end.isoformat()}",
        "--format=%H%x00%gD%x00%gs",
    )
    events = []
    for line in output.splitlines():
        commit, selector, action = line.split("\0")
        ref, _, timestamp = selector.rpartition("@{")
        moment = datetime.fromisoformat(timestamp.removesuffix("}"))
        if start <= moment < end:
            kind = "remote" if ref.startswith("refs/remotes/") else "local"
            events.append({
                "commit": commit, "ref": ref, "time": moment.isoformat(),
                "action": action, "kind": kind,
                "issue_keys": issue_keys(ref + " " + action) if kind == "local" else [],
            })
    return events


def publication_status(root):
    output = git(root, "for-each-ref", "--format=%(refname)%00%(upstream)", "refs/heads")
    branches = []
    for line in output.splitlines():
        ref, upstream = line.split("\0")
        if ref.startswith("refs/heads/trash/"):
            continue
        unpublished = int(git(root, "rev-list", "--count", ref, "--not", "--remotes"))
        branch = {
            "branch": ref.removeprefix("refs/heads/"), "upstream": upstream or None,
            "issue_keys": issue_keys(ref), "unpublished_commits": unpublished,
        }
        if not upstream:
            branch["tracking"] = "none"
        else:
            try:
                behind, ahead = git(
                    root, "rev-list", "--left-right", "--count", f"{upstream}...{ref}",
                ).split()
                branch.update(
                    tracking="remote" if upstream.startswith("refs/remotes/") else "local",
                    ahead=int(ahead), behind=int(behind),
                )
            except subprocess.CalledProcessError:
                branch["tracking"] = "missing"
        branches.append(branch)
    return branches


def publication_report(branches, events, observed_branches):
    active = set(observed_branches)
    for event in events:
        if event["kind"] != "local":
            continue
        if event["ref"].startswith("refs/heads/"):
            active.add(event["ref"].removeprefix("refs/heads/"))
        checkout = re.fullmatch(r"checkout: moving from (\S+) to (\S+)", event["action"])
        if checkout:
            active.update(checkout.groups())
    active = {branch for branch in active if not branch.startswith("trash/")}
    concerns = set(issue_keys(" ".join(active)))
    relevant = []
    historical = {
        "checked_branches": 0, "unpublished_branches": 0,
        "ahead_of_remote_upstream": 0, "missing_upstreams": 0,
    }
    for branch in branches:
        if branch["branch"] in active or concerns.intersection(branch["issue_keys"]):
            relevant.append(branch)
        else:
            historical["checked_branches"] += 1
            historical["unpublished_branches"] += branch["unpublished_commits"] > 0
            historical["ahead_of_remote_upstream"] += (
                branch["tracking"] == "remote" and branch["ahead"] > 0
            )
            historical["missing_upstreams"] += branch["tracking"] == "missing"
    return {"day_relevant": relevant, "historical": historical}


def own_email(root):
    ident = git(root, "var", "GIT_AUTHOR_IDENT")
    return re.search(r"<([^>]*)>", ident).group(1)


def repository_evidence(root, start, end, branches=()):
    worktrees = [
        field.removeprefix("worktree ")
        for field in git(root, "worktree", "list", "--porcelain", "-z").split("\0")
        if field.startswith("worktree ")
    ]
    events = reflog_activity(root, start, end)
    for worktree in worktrees:
        if worktree != root and Path(worktree).is_dir():
            for event in reflog_activity(worktree, start, end, "HEAD"):
                events.append({**event, "worktree": worktree})
    commits = []
    email = own_email(root)
    output = git(
        root, "log", "--all", "--reflog",
        f"--since-as-filter={start.isoformat()}", f"--until={end.isoformat()}",
        "--format=%H%x00%aI%x00%cI%x00%an%x00%ae%x00%s",
    )
    for line in output.splitlines():
        commit, authored, committed, author, author_email, subject = line.split("\0")
        if start <= datetime.fromisoformat(committed) < end:
            commits.append({
                "commit": commit, "authored": authored, "committed": committed,
                "author": author, "own": author_email == email, "subject": subject, "issue_keys": issue_keys(subject),
            })
    publication = publication_status(root)
    return {
        "root": root, "worktrees": worktrees, "commits": commits, "reflog": events,
        "issue_keys": sorted({
            key for event in events if event["kind"] == "local"
            for key in event["issue_keys"]
        }),
        "publication": publication,
        "publication_report": publication_report(publication, events, branches),
    }


def collect(day, paths, branches):
    start = datetime.combine(day, time.min).astimezone()
    end = datetime.combine(day + timedelta(days=1), time.min).astimezone()
    result = evidence.new("git.activity", day, {"unresolved_paths": [], "repositories": []})
    repositories = {}
    for path in sorted(set(paths)):
        resolved = repository_for(path)
        if resolved is None:
            result["data"]["unresolved_paths"].append(path)
            continue
        root, common = resolved
        repositories.setdefault(common, {"root": root, "paths": []})["paths"].append(path)
    for repository in repositories.values():
        try:
            repository.update(repository_evidence(repository["root"], start, end, branches))
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            repository["error"] = str(error)
            evidence.warn(result, f"{repository['root']}: {error}")
        result["data"]["repositories"].append(repository)
    return result


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Collect a local day's commits, reflog events and worktrees for the repositories "
            "containing --path, plus current publication status of local branches except "
            "trash/*. Read-only; no fetch or push. Write the evidence JSON to --output and print "
            "each repository's publication report with day-relevant branches and historical "
            "totals. `--branch` names branches known to have been worked on, which counts them "
            "as day-relevant. Exit 0 for complete collection, 1 for partial evidence."
        ),
    )
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--path", action="append", default=[], help="Directory touched that day; repeatable")
    parser.add_argument("--branch", action="append", default=[], help="Branch worked on that day; repeatable")
    parser.add_argument("--output", type=Path, required=True, help="Evidence JSON file")
    arguments = parser.parse_args()
    result = collect(arguments.date, arguments.path, arguments.branch)
    return evidence.write(
        result, arguments.output,
        repositories=len(result["data"]["repositories"]),
        unresolved_paths=result["data"]["unresolved_paths"],
        publication_reports=[
            {"root": repository["root"], **repository["publication_report"]}
            for repository in result["data"]["repositories"] if "publication_report" in repository
        ],
    )


if __name__ == "__main__":
    raise SystemExit(main())
