import re
from pathlib import Path
from string import Template

from . import agents, gitops
from .board import Board
from .config import ROOT, Config
from .notes import Note, guard, stamp

PROMPTS = ROOT / "config" / "prompts"
NAMES = {"forge": "Forge", "lens": "Lens", "scout": "Scout", "human": "Human"}


class Blocked(RuntimeError):
    pass


def prompt(name: str, **values) -> str:
    return Template((PROMPTS / f"{name}.md").read_text(encoding="utf-8")).substitute(**values)


class Pipeline:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def note(self, target: str) -> Note:
        return Note(self.cfg.vault / f"{target}.md")

    def lane(self, key: str) -> str:
        return self.cfg.lanes[key]

    def move(self, target: str, key: str, status: str) -> None:
        Board(self.cfg.board).move(target, self.lane(key))
        self.note(target).set("status", status)

    def handoff(self, target: str, frm: str, to: str, text: str) -> None:
        line = f"- {stamp()} · {NAMES[frm]} → {NAMES[to]} · {text}"
        self.note(target).append("Handoffs", line)
        activity = self.cfg.activity
        activity.parent.mkdir(parents=True, exist_ok=True)
        entry = f"- {stamp()} · [[{target}|{self.note(target).get('id')}]] · {NAMES[frm]} → {NAMES[to]} · {text}\n"
        with activity.open("a", encoding="utf-8") as fh:
            fh.write(entry)

    def next_task(self) -> str | None:
        board = Board(self.cfg.board)
        for key in ("review", "progress", "todo"):
            for target in board.targets(self.lane(key)):
                if self.note(target).get("phase", "new") != "blocked":
                    return target
        return None

    def run(self) -> int:
        done = 0
        while (target := self.next_task()):
            self.step(target)
            done += 1
        return done

    def step(self, target: str) -> None:
        note = self.note(target)
        phase = note.get("phase") or "new"
        handlers = {
            "new": self.plan, "planned": self.answer, "answered": self.build,
            "built": self.review, "rework": self.rework,
        }
        if phase == "new":
            self.move(target, "progress", "in progress")
        try:
            handlers[phase](target, note)
        except agents.QuotaError:
            raise
        except (Blocked, agents.AgentError, RuntimeError) as err:
            note.set("phase", "blocked")
            note.append("Handoffs", f"- {stamp()} · blocked · {str(err)[:200]}")

    def work(self, agent: str, note: Note, allowed: set[str], text: str, cwd: Path, label: str) -> None:
        with guard(note, allowed):
            agents.run(agent, text, cwd, self.cfg, f"{note.get('id')}-{label}")

    def plan(self, target: str, note: Note) -> None:
        wd = gitops.prepare_branch(self.cfg, self.cfg.repo["base"])
        self.work("forge", note, {"Plan", "Open questions"}, prompt("plan", note=note.path, workdir=wd), wd, "plan")
        if len(note.section("Plan")) < 20:
            raise Blocked("Forge did not write a plan")
        note.set("phase", "planned")
        questions = len(note.open_questions())
        who = "scout" if questions else "forge"
        self.handoff(target, "forge", who, f"plan written, {questions} open question(s)")

    def answer(self, target: str, note: Note) -> None:
        if note.open_questions():
            self.work("scout", note, {"Open questions"}, prompt("answer", note=note.path), self.cfg.vault, "answer")
            self.handoff(target, "scout", "forge", f"{len(note.open_questions())} question(s) left unanswered")
        note.set("phase", "answered")

    def build(self, target: str, note: Note) -> None:
        branch = note.get("branch") or f"task/{Path(target).name.lower()}"
        wd = gitops.prepare_branch(self.cfg, branch)
        base = self.cfg.repo["base"]
        self.work("forge", note, {"Build log"}, prompt("build", note=note.path, workdir=wd, branch=branch, base=base), wd, "build")
        url = self.ensure_pr(branch, note)
        note.set("branch", branch)
        note.set("pr", url)
        note.set("phase", "built")
        self.move(target, "review", "review")
        self.handoff(target, "forge", "lens", f"pull request ready: {url}")

    def ensure_pr(self, branch: str, note: Note) -> str:
        gitops.commit_pending(self.cfg, note.get("title"))
        if gitops.ahead(self.cfg, branch) == 0:
            raise Blocked("Forge made no commits")
        summary = gitops.summary(self.cfg, branch)
        if not note.section("Build log"):
            note.append("Build log", summary)
        gitops.push(self.cfg, branch)
        url = gitops.pr_url(self.cfg, branch)
        if not url:
            log = note.section("Build log")
            body = summary if log == summary else f"{log}\n\n{summary}"
            url = gitops.open_pr(self.cfg, branch, note.get("title"), body)
        return url

    def review(self, target: str, note: Note) -> None:
        branch, pr = note.get("branch"), note.get("pr")
        wd = gitops.checkout(self.cfg, branch)
        base = self.cfg.repo["base"]
        self.work("lens", note, {"Review"}, prompt("review", note=note.path, workdir=wd, branch=branch, base=base, pr=pr), wd, f"review-{note.get('rounds', '0')}")
        text = note.section("Review")
        verdict = next((ln for ln in text.splitlines() if ln.lower().startswith("verdict:")), "")
        if not verdict:
            raise Blocked("Lens wrote no verdict")
        gitops.comment(self.cfg, pr, text)
        rounds = int(note.get("rounds") or 0)
        approved = "approve" in verdict.lower() and "change" not in verdict.lower()
        if approved or rounds >= self.cfg.max_rounds:
            note.set("phase", "reviewed")
            self.move(target, "human", "human review")
            self.handoff(target, "lens", "human", verdict)
            return
        note.append("Review history", f"### Round {rounds + 1}\n\n{text}\n")
        note.set("rounds", str(rounds + 1))
        note.set("phase", "rework")
        self.move(target, "progress", "in progress")
        self.handoff(target, "lens", "forge", f"{verdict} (round {rounds + 1})")

    def rework(self, target: str, note: Note) -> None:
        branch = note.get("branch")
        wd = gitops.checkout(self.cfg, branch)
        self.work("forge", note, {"Build log"}, prompt("rework", note=note.path, workdir=wd, branch=branch), wd, f"rework-{note.get('rounds')}")
        gitops.commit_pending(self.cfg, f"Address review: {note.get('title')}")
        gitops.push(self.cfg, branch)
        note.set("phase", "built")
        self.move(target, "review", "review")
        self.handoff(target, "forge", "lens", "fixes pushed")
