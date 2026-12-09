---
id: T-001
title: CSV export
status: human review
phase: reviewed
rounds: 0
repo: hussainmunir1908/pocket-todo
branch: task/t-001-csv-export
pr: https://github.com/hussainmunir1908/pocket-todo/pull/1
created: 2026-12-10 04:15
---

# CSV export

## Spec

People want to get their todo list into a spreadsheet. Add a way to export the list as CSV.

## Plan

1. Add a `export_csv` function to `pockettodo/store.py` that converts current items to CSV format.
2. Add an `export` command to the argument parser in `pockettodo/cli.py`.
3. Implement the `export` command in `pockettodo/cli.py` to write the CSV content to standard output.
4. Add a test case for CSV generation in `tests/test_cli.py`.

## Open questions

- [x] Should the CSV output include a header row?
  - Scout: Yes, include a header. It makes the columns clear when I open it in Excel.
- [x] Should the command take an optional filename argument to save to a file, or always output to stdout?
  - Scout: Output to stdout. I prefer to pipe it to a file myself, keeps the command simple.
- [x] How should commas or quotes in task titles be handled for CSV compatibility?
  - Scout: Use standard CSV quoting. If the task title has a comma or quote, I need the cell to display correctly in Excel without breaking the file structure.

## Build log

I implemented an `export_csv` function in `pockettodo/store.py` that utilizes the standard `csv` library for proper handling of special characters in titles, including a header row. I then added an `export` command to the CLI in `pockettodo/cli.py` and verified the functionality with a new test case in `tests/test_cli.py` that checks for correct CSV formatting.

## Review

Verdict: approve

- Checked `pockettodo/store.py` (line 7-16) and confirmed the use of `csv.writer` correctly handles fields containing commas or quotes.
- Verified the `export` command in `pockettodo/cli.py` (line 39) outputs to stdout as requested, without adding extra trailing newlines.
- Validated test coverage in `tests/test_cli.py` (line 43-49), which includes an edge case for titles containing commas.
- Confirmed the implementation matches the plan and requirements.

## Handoffs

- 2026-12-10 04:17 · Forge → Scout · plan written, 3 open question(s)
- 2026-12-10 04:18 · Scout → Forge · 0 question(s) left unanswered
- 2026-12-10 04:20 · Forge → Lens · pull request ready: https://github.com/hussainmunir1908/pocket-todo/pull/1
- 2026-12-10 04:21 · Lens → Human · Verdict: approve

