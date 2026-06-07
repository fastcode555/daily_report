#!/usr/bin/env python3
"""Daily report helper.

Collects commits that have been merged into each repo's release branch
(i.e. completed and pushed) for a given day, and produces a pre-filled
Google Form link.

Usage:
    python3 daily_report.py [YYYY-MM-DD]
        Fetch + auto-detect target branch + print that day's merged commits,
        grouped by repo, as raw material for rewriting into an English report.

    python3 daily_report.py [YYYY-MM-DD] --work "<English report text>"
        Print the complete pre-filled form URL, using the given text for the
        "What did you work on today?" field, and save the report to
        reports/YYYY-MM-DD.md for local viewing.

Default date is today. The rewriting of commits into fluent English is done by
Claude, not by this script.
"""

import argparse
import datetime
import os
import subprocess
import sys
import urllib.parse

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = "/Users/barry/Code/infinity"
REPOS = ["uncs", "everlast_core", "umpay"]
AUTHOR = "barry018.infinity@gmail.com"
NAME = "Barry"

FORM_BASE = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLSdoIeNN7WjfLt2nG8GZnmkqhukSdLDDTNvX7sdz5Wexj6M-Kw/viewform"
)
ENTRY_NAME = "2005403476"
ENTRY_DATE = "2061238086"
ENTRY_WORK = "1946788844"


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def run_git(repo, args):
    """Run a git command in BASE_DIR/repo, return CompletedProcess."""
    return subprocess.run(
        ["git", "-C", os.path.join(BASE_DIR, repo)] + args,
        capture_output=True,
        text=True,
    )


def fetch(repo):
    """Update remote-tracking refs; ignore failures (offline, auth, etc.)."""
    run_git(repo, ["fetch", "--prune", "origin"])


def detect_target_branch(repo):
    """Pick the most recently updated origin/release* branch.

    Falls back to origin/main when the repo has no release branches.
    """
    r = run_git(
        repo,
        [
            "for-each-ref",
            "--format=%(refname:short) %(committerdate:unix)",
            "refs/remotes/origin",
        ],
    )
    candidates = []
    for line in r.stdout.splitlines():
        parts = line.rsplit(" ", 1)
        if len(parts) != 2:
            continue
        name, ts = parts
        if name.startswith("origin/release") and ts.isdigit():
            candidates.append((int(ts), name))
    if candidates:
        candidates.sort(reverse=True)
        return candidates[0][1]
    return "origin/main"


def get_commits(repo, branch, date):
    """Return list of (short_hash, subject) merged into `branch` on `date`.

    `date` is a datetime.date. Filtered by commit (committer) date, author,
    and excluding merge commits.
    """
    since = f"{date.isoformat()} 00:00:00"
    until = f"{date.isoformat()} 23:59:59"
    r = run_git(
        repo,
        [
            "log",
            branch,
            f"--author={AUTHOR}",
            "--no-merges",
            f"--since={since}",
            f"--until={until}",
            "--pretty=%h\t%s",
        ],
    )
    commits = []
    for line in r.stdout.splitlines():
        if "\t" in line:
            h, s = line.split("\t", 1)
            commits.append((h, s.strip()))
    return commits


# ---------------------------------------------------------------------------
# Form URL
# ---------------------------------------------------------------------------

def build_url(date, work_text):
    """Build the pre-filled Google Form URL for the given date and report."""
    params = {
        f"entry.{ENTRY_NAME}": NAME,
        f"entry.{ENTRY_DATE}_year": str(date.year),
        f"entry.{ENTRY_DATE}_month": str(date.month),
        f"entry.{ENTRY_DATE}_day": str(date.day),
        f"entry.{ENTRY_WORK}": work_text,
    }
    query = "usp=pp_url&" + urllib.parse.urlencode(params)
    return f"{FORM_BASE}?{query}"


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_collect(date):
    """Fetch, detect branches, and print merged commits grouped by repo."""
    print(f"Daily report draft for {date.isoformat()}")
    print("=" * 42)
    print()

    total = 0
    for repo in REPOS:
        fetch(repo)
        branch = detect_target_branch(repo)
        commits = get_commits(repo, branch, date)
        total += len(commits)
        print(f"[{repo}]  ({branch})")
        if commits:
            for h, s in commits:
                print(f"- {h}  {s}")
        else:
            print("(no merged commits this day)")
        print()

    if total == 0:
        print("No merged commits found for this day across any repo.")
    else:
        print("Next: rewrite the above into a fluent English report, then run:")
        print(f'  python3 daily_report.py {date.isoformat()} '
              f'--work "<english report>"')


def save_report(date, work_text, url):
    """Save the report to reports/YYYY-MM-DD.md next to this script."""
    reports_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "reports"
    )
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, f"{date.isoformat()}.md")
    content = (
        f"# Daily Report — {date.isoformat()}\n\n"
        f"## What did you work on today?\n\n{work_text}\n\n"
        f"## Pre-filled form link\n\n{url}\n"
    )
    with open(path, "w") as f:
        f.write(content)
    return path


def cmd_link(date, work_text):
    """Print the complete pre-filled form URL and save the report locally."""
    url = build_url(date, work_text)
    path = save_report(date, work_text, url)
    # Saved-path notice goes to stderr so stdout stays just the URL.
    print(f"(saved {path})", file=sys.stderr)
    print(url)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        sys.exit(f"Invalid date '{s}', expected YYYY-MM-DD")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Daily report helper")
    parser.add_argument("date", nargs="?", default=None,
                        help="Target date YYYY-MM-DD (default: today)")
    parser.add_argument("--work", default=None,
                        help="Rewritten English report; prints the form link")
    args = parser.parse_args(argv)

    date = parse_date(args.date) if args.date else datetime.date.today()

    if args.work is not None:
        cmd_link(date, args.work)
    else:
        cmd_collect(date)


if __name__ == "__main__":
    main()
