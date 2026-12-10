---
id: T-003
title: Due dates and overdue list
status: human review
phase: reviewed
rounds: 1
repo: hussainmunir1908/pocket-todo
branch: task/t-003-due-dates-and-overdue-list
pr: https://github.com/hussainmunir1908/pocket-todo/pull/3
created: 2026-12-10 15:07
---

# Due dates and overdue list

## Spec

Let me give a task a due date and list only what is overdue. Dates are typed as YYYY-MM-DD, and anything else is refused with a clear message.

## Plan

1. Update `pockettodo/store.py` to support optional due dates (storing `due` as string or None) and validate YYYY-MM-DD format using `datetime.date.fromisoformat` or regex.
2. Add a helper in `store.py` or `cli.py` to check if a task is overdue (due date < current date and not done).
3. Update `pockettodo/cli.py` `add` parser to accept an optional due date argument (e.g. `--due YYYY-MM-DD`).
4. Update `pockettodo/cli.py` `list` parser or add an `overdue` command/flag (spec says "list only what is overdue", let's check how list or overdue should be invoked; wait, let's list concrete steps).
5. Implement an `overdue` command or a `--overdue` flag for `list` in `pockettodo/cli.py` to filter and print only overdue items.
6. Add unit tests in `tests/test_cli.py` and `tests/test_store.py` (or within `test_cli.py`) for valid/invalid due dates, adding tasks with due dates, and listing overdue tasks.

## Open questions

- [x] Should the command to list overdue tasks be `pockettodo overdue` or `pockettodo list --overdue`?
  - Scout: `pockettodo list --overdue` is simpler to remember alongside my usual workflow.
- [x] What is the exact error message and exit code when an invalid date format is supplied?
  - Scout: A clear message like "Error: invalid date format" with exit code 1 so scripts catch it.
- [x] Should completed tasks be considered overdue even if their due date is in the past?
  - Scout: No, once it is done I am finished with it, so it should not show up as overdue.

## Build log

Added optional `--due YYYY-MM-DD` support to the `add` command with ISO date format validation, and implemented `list --overdue` to show uncompleted tasks whose due date is in the past. Verified all functionality successfully using python unit tests.
Strict YYYY-MM-DD format validation using regex has been added along with unit tests covering missing hyphens and invalid separators.

## Review

Verdict: approve
- `pockettodo/store.py:23`: Strict YYYY-MM-DD validation using regex combined with `date.fromisoformat` correctly rejects non-matching formats such as missing hyphens or invalid separators.
- `tests/test_cli.py:48`: Comprehensive unit tests verify that invalid date formats correctly produce exit code 1 and error messages.
- `pockettodo/cli.py:45`: The `list --overdue` implementation correctly filters out completed tasks and checks past due dates.
- `pockettodo/cli.py:38`: Backward compatibility with older storage files lacking the `due` key is properly maintained.

## Handoffs

- 2026-12-10 15:10 · Forge → Scout · plan written, 3 open question(s)
- 2026-12-10 15:30 · Scout → Forge · 0 question(s) left unanswered
- 2026-12-10 15:33 · Forge → Lens · pull request ready: https://github.com/hussainmunir1908/pocket-todo/pull/3
- 2026-12-10 15:34 · Lens → Human · Verdict: approve
- 2026-12-10 15:36 · Human → Lens · re-review requested with the tighter Lens prompt
- 2026-12-10 15:42 · Lens → Forge · Verdict: changes requested (round 1)
- 2026-12-10 15:44 · Forge → Lens · fixes pushed
- 2026-12-10 15:45 · Lens → Human · Verdict: approve

## Review history

### Round 1

Verdict: changes requested
- `pockettodo/store.py:25`: `date.fromisoformat(due)` accepts YYYY-MM-DD strings without hyphens (e.g., `20261231`), whereas the spec states "Dates are typed as YYYY-MM-DD, and anything else is refused with a clear message."
- `tests/test_cli.py`: There are no unit tests verifying that date strings without hyphens or with incorrect separators are properly refused.
- `pockettodo/cli.py:38`: Listing tasks handles items loaded from older storage versions (without a `due` key) correctly via `.get('due')`, which is well implemented.
- `pockettodo/cli.py:45`: The `list --overdue` implementation correctly filters out completed tasks and checks the due dates as specified.

