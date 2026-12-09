import argparse
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from dispatcher import config, pipeline
from dispatcher.board import Board
from dispatcher.notes import Note, guard

ROOT = Path(__file__).resolve().parent.parent


def make_cfg(tmp: Path) -> config.Config:
    shutil.copytree(ROOT / "vault", tmp / "vault", ignore=shutil.ignore_patterns(".obsidian", "Tasks"))
    (tmp / "vault" / "Tasks").mkdir()
    board = tmp / "vault" / "Board.md"
    cards = re.compile(r"(?m)^- \[[ x]\] .*\n")
    board.write_text(cards.sub("", board.read_text(encoding="utf-8")), encoding="utf-8")
    real = config.load()
    return config.Config(
        vault=tmp / "vault", lanes=real.lanes, repo=real.repo,
        agents=real.agents, max_rounds=1, throttle=0, retries=1, quota_wait=0,
    )


class FakeAgents:
    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.calls = []

    def run(self, agent, prompt, cwd, cfg, label):
        self.calls.append(label)
        note = Note(Path(prompt.split("Task note: ")[1].split()[0]))
        if "plan" in label:
            note.append("Plan", "1. Add the export option to the list command and test it.")
            note.append("Open questions", "- [ ] How should commas be handled?")
        elif "answer" in label:
            note.path.write_text(note.text.replace("- [ ] How", "- [x] How"), encoding="utf-8")
        elif "review" in label:
            verdict = self.verdicts.pop(0)
            text = note.text.replace("## Review\n", f"## Review\n\nVerdict: {verdict}\n", 1)
            note.path.write_text(text, encoding="utf-8")
        return "ok"


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = make_cfg(Path(self.tmp.name))
        from dispatcher.__main__ import cmd_new
        args = argparse.Namespace(title="CSV export", spec="Export tasks as CSV.", lane="todo")
        cmd_new(args, self.cfg)

    def tearDown(self):
        self.tmp.cleanup()

    def start_git_stubs(self):
        stubs = {
            "prepare_branch": lambda cfg, b: Path(self.tmp.name),
            "checkout": lambda cfg, b: Path(self.tmp.name),
            "ahead": lambda cfg, b: 1,
            "pr_url": lambda cfg, b: "https://example.test/pr/1",
            "comment": lambda *a: None,
            "push": lambda *a: None,
            "commit_pending": lambda *a: None,
            "summary": lambda cfg, b: "Changes: stub",
        }
        for name, stub in stubs.items():
            patch = mock.patch.object(pipeline.gitops, name, stub)
            patch.start()
            self.addCleanup(patch.stop)

    def run_pipeline(self, verdicts):
        fake = FakeAgents(verdicts)
        self.start_git_stubs()
        patch = mock.patch.object(pipeline.agents, "run", fake.run)
        patch.start()
        self.addCleanup(patch.stop)
        pipeline.Pipeline(self.cfg).run()
        return fake

    def lane_of(self, name):
        board = Board(self.cfg.board)
        return next(lane for lane in board.lanes if any(name in t for t in board.targets(lane)))

    def test_happy_path_ends_in_human_review(self):
        fake = self.run_pipeline(["approve"])
        self.assertEqual(self.lane_of("T-001"), "Human Review")
        note = next(self.cfg.tasks.glob("T-001*.md"))
        self.assertEqual(Note(note).get("pr"), "https://example.test/pr/1")
        self.assertEqual(
            [c.split("-", 2)[2] for c in fake.calls], ["plan", "answer", "build", "review-0"]
        )

    def test_changes_requested_loops_back_once(self):
        fake = self.run_pipeline(["changes requested", "changes requested"])
        self.assertEqual(self.lane_of("T-001"), "Human Review")
        self.assertIn("rework-1", fake.calls[-2])
        self.assertEqual(Note(next(self.cfg.tasks.glob("T-001*.md"))).get("rounds"), "1")

    def test_missing_plan_blocks_the_task(self):
        self.start_git_stubs()
        with mock.patch.object(pipeline.agents, "run", lambda *a, **k: "ok"):
            pipeline.Pipeline(self.cfg).run()
        note = Note(next(self.cfg.tasks.glob("T-001*.md")))
        self.assertEqual(note.get("phase"), "blocked")
        self.assertEqual(self.lane_of("T-001"), "In Progress (Agent)")

    def test_quota_error_pauses_without_blocking(self):
        self.start_git_stubs()

        def exhausted(*args, **kwargs):
            raise pipeline.agents.QuotaError("quota")

        with mock.patch.object(pipeline.agents, "run", exhausted):
            with self.assertRaises(pipeline.agents.QuotaError):
                pipeline.Pipeline(self.cfg).run()
        note = Note(next(self.cfg.tasks.glob("T-001*.md")))
        self.assertEqual(note.get("phase"), "new")


class GuardTest(unittest.TestCase):
    def test_agent_edits_outside_its_sections_are_undone(self):
        handoff = "- 2026-12-10 03:45 · Forge → Scout · plan written"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "T.md"
            path.write_text(
                f"---\nid: T-001\npr:\n---\n\n# Title\n\n## Spec\n\nkeep me\n\n## Review\n\n## Handoffs\n\n{handoff}\n",
                encoding="utf-8",
            )
            note = Note(path)
            with guard(note, {"Review"}):
                path.write_text(
                    "---\nid: T-999\npr: junk\n---\n\n# Title\n\n## Spec\n\nchanged\n\n## Review\n\n"
                    f"Verdict: approve\npr: junk\n{handoff}\n\n## Handoffs\n\n",
                    encoding="utf-8",
                )
            self.assertEqual(note.get("id"), "T-001")
            self.assertEqual(note.section("Spec"), "keep me")
            self.assertEqual(note.section("Review"), "Verdict: approve")
            self.assertIn("plan written", note.section("Handoffs"))


if __name__ == "__main__":
    unittest.main()
