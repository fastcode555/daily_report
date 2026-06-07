# Daily Report Automation — Design

Date: 2026-06-07
Owner: Barry (barry018.infinity@gmail.com)

## Goal

Each working day, collect the commits that have actually been **merged into the
release branch** (i.e. completed and pushed) across a set of repos, turn them
into a fluent **English** daily report, and produce a **pre-filled Google Form
link** that Barry clicks to review and submit.

Form: Daily Report Form
(`https://docs.google.com/forms/d/e/1FAIpQLSdoIeNN7WjfLt2nG8GZnmkqhukSdLDDTNvX7sdz5Wexj6M-Kw/viewform`)

## Scope

Repos scanned (under `/Users/barry/Code/infinity`):

- `uncs`
- `everlast_core`
- `umpay`

Author filter: `barry018.infinity@gmail.com`.

Local-only / unmerged commits are intentionally **excluded** — if it is not on
the release branch, it is treated as "not done yet" and left out.

## Architecture

A single reusable script `daily_report.py` (Python 3, stdlib only) handles the
**deterministic** work. The **rewriting into fluent English** is done by Claude
(in a Claude Code session), not by the script — so no API key is required.

### Two usages

1. `python3 daily_report.py [YYYY-MM-DD]`
   - Default date = today.
   - `git fetch --prune origin` on each repo.
   - Auto-detect each repo's target branch.
   - Collect that day's merged commits per repo.
   - Print the raw commit list grouped by repo (for Claude to read & rewrite).

2. `python3 daily_report.py [YYYY-MM-DD] --work "<English report text>"`
   - Skip nothing on dates, but use the provided text as the
     "What did you work on today?" content.
   - Print the **complete pre-filled form URL** (everything URL-encoded) to
     stdout (the saved-path notice goes to stderr).
   - Also **save the report** to `reports/YYYY-MM-DD.md` (report text + link)
     for local viewing and version history.

Daily flow: run usage (1) → Claude rewrites commits into fluent English → run
usage (2) with that text → hand the link to Barry.

### Target branch auto-detection (per repo)

1. After fetch, list remote branches matching `origin/release*`.
2. Pick the one whose tip has the **most recent commit date**.
3. If there is no `origin/release*` branch, fall back to `origin/main`.

Verified results on 2026-06-07:

| Repo | Detected target |
|------|-----------------|
| uncs | `origin/release1.0.0` |
| umpay | `origin/release3.2.3` (matches Barry's `umpay_app_barry_3.2.3`) |
| everlast_core | `origin/main` (no release branch) |

### Commit selection (per repo)

```
git log <target-branch> \
  --author=barry018.infinity@gmail.com \
  --no-merges \
  --since="<date> 00:00" --until="<date> 23:59" \
  --pretty=...
```

- On the target branch ⇒ merged & pushed.
- `--no-merges` ⇒ drops MR merge nodes and pull-merge nodes.
- Date is filtered by **commit date** (the "today" definition chosen by Barry).
- A repo with no qualifying commits that day is skipped in the output.

## Form field mapping (entry IDs verified from form HTML)

| Field | entry ID | Pre-filled value |
|-------|----------|------------------|
| Name | `2005403476` | `Barry` |
| Date | `2061238086` | target date → `_year` / `_month` / `_day` |
| What did you work on today? | `1946788844` | rewritten English report |
| Any Challenging or issues? | `1741454898` | (left empty) |
| Complete (percentage %) | `187524300` | (left empty — Barry fills) |
| Priority Level of Tasks Done | `538616178` | (left empty) |
| Additional Notes or Comments | `704654637` | (left empty) |

Date field is a Google Forms date question, so it is pre-filled with three
params: `entry.2061238086_year`, `entry.2061238086_month`,
`entry.2061238086_day`.

Pre-fill URL base:
`.../viewform?usp=pp_url&entry.<id>=<value>&...`

## Report content rules

- Fluent **English** sentences, rewritten from commit messages by Claude.
- **Do not** include branch names or repo names in the submitted report text.
  (Repo grouping is only shown in usage (1) for Claude's benefit.)
- Empty day → report says no merged work that day; Barry decides whether to
  submit.

## Configuration (top of script)

- `REPOS = ["uncs", "everlast_core", "umpay"]`
- `BASE_DIR = "/Users/barry/Code/infinity"`
- `AUTHOR = "barry018.infinity@gmail.com"`
- `FORM` base URL + the entry-ID map above.
- `NAME = "Barry"`

## Version control

The folder is a git repo tracking `origin =
https://github.com/fastcode555/daily_report.git` (branch `main`). Both the
script and the generated `reports/*.md` are committed so reports are viewable
and versioned across machines. `.claude/` and `.playwright-mcp/` are gitignored.

## Out of scope (YAGNI)

- No automatic form submission (Barry reviews & submits manually).
- No scheduled/cron job (run on demand).
- No API-based rewriting.
- Complete %, challenges, priority, notes are not auto-filled.
```

