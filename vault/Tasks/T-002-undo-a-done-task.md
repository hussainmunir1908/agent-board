---
id: T-002
title: Undo a done task
status: human review
phase: reviewed
rounds: 0
repo: hussainmunir1908/pocket-todo
branch: task/t-002-undo-a-done-task
pr: https://github.com/hussainmunir1908/pocket-todo/pull/2
created: 2026-12-10 04:23
---

# Undo a done task

## Spec

People sometimes mark a task as done by mistake. Let them undo that.

## Plan

1. Add an `undo(item_id: int)` function to `pockettodo/store.py` to set `done` to `False`.
2. Update `pockettodo/cli.py` to add an `undo` subcommand.
3. Update `pockettodo/cli.py` to implement the `undo` logic in `main()`.
4. Add a `test_undo` function in `tests/test_cli.py` to verify the functionality.

## Open questions

- [x] Should the `undo` command be called `undo` or `undone`?
  - Scout: `undo`, it’s shorter to type when I’m clearing my list in a rush.
- [x] If I undo a task that is already incomplete, should it error or just confirm?
  - Scout: Just confirm, it’s less annoying if I don't have to worry about the state.
- [x] What message should be printed to the user upon a successful undo?
  - Scout: "Task [ID] marked as pending", it’s clean and fits perfectly in my Excel spreadsheet.

## Build log

Added `undo` functionality to `store.py` and the CLI interface to allow reverting a completed task to pending state. Tested using unittest suite and confirmed all tests pass successfully.

## Review

Verdict: approve
- Checked the implementation of `undo` in `pockettodo/store.py` (lines 39-47), which correctly updates the `done` status.
- Verified the CLI integration in `pockettodo/cli.py` (lines 17-18, 37-43) and confirmed the requested output message format.
- Reviewed the tests in `tests/test_cli.py` (lines 43-56), which cover both successful undo and error handling for missing IDs.
- Manually verified the functionality via command line, confirming tasks correctly transition to pending state.

## Handoffs

- 2026-12-10 04:25 · Forge → Scout · plan written, 3 open question(s)
- 2026-12-10 04:26 · Scout → Forge · 0 question(s) left unanswered
- 2026-12-10 04:28 · Forge → Lens · pull request ready: https://github.com/hussainmunir1908/pocket-todo/pull/2
- 2026-12-10 04:29 · Lens → Human · Verdict: approve

