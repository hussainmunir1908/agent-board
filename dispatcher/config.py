import json
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Config:
    vault: Path
    lanes: dict
    repo: dict
    agents: dict
    max_rounds: int
    throttle: int
    retries: int
    quota_wait: int

    @property
    def board(self) -> Path:
        return self.vault / "Board.md"

    @property
    def tasks(self) -> Path:
        return self.vault / "Tasks"

    @property
    def activity(self) -> Path:
        return self.vault / "Log" / "Activity.md"

    @property
    def workdir(self) -> Path:
        return ROOT / "workspace" / self.repo["remote"].split("/")[1]


def load() -> Config:
    raw = json.loads((ROOT / "config" / "board.json").read_text(encoding="utf-8"))
    return Config(
        vault=ROOT / raw["vault"],
        lanes=raw["lanes"],
        repo={**raw["repo"], "remote": os.environ.get("BOARD_REPO", raw["repo"]["remote"])},
        agents=raw["agents"],
        max_rounds=raw["max_review_rounds"],
        throttle=raw["throttle_seconds"],
        retries=raw["retries"],
        quota_wait=raw["quota_wait_seconds"],
    )


def models() -> dict:
    return json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))
