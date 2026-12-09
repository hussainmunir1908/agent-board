import re
from pathlib import Path

CARD = re.compile(r"^- \[[ x]\] (.*)$")
LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
SETTINGS = "%% kanban:settings"


class Board:
    def __init__(self, path: Path):
        self.path = path
        self._read()

    def _read(self) -> None:
        text = self.path.read_text(encoding="utf-8")
        body, _, tail = text.partition(SETTINGS)
        self.footer = SETTINGS + tail if tail else ""
        head, *sections = re.split(r"(?m)^## ", body)
        self.header = head
        self.lanes: dict[str, list[str]] = {}
        for section in sections:
            name, *lines = section.splitlines()
            self.lanes[name.strip()] = [ln for ln in lines if CARD.match(ln)]

    def save(self) -> None:
        parts = [self.header.rstrip("\n") + "\n"]
        for name, cards in self.lanes.items():
            block = "\n".join(cards)
            parts.append(f"## {name}\n\n{block}\n" if cards else f"## {name}\n")
        text = "\n".join(parts)
        if self.footer:
            text += "\n\n" + self.footer
        self.path.write_text(text, encoding="utf-8")

    def targets(self, lane: str) -> list[str]:
        found = []
        for card in self.lanes.get(lane, []):
            match = LINK.search(card)
            if match:
                found.append(match.group(1))
        return found

    def add(self, lane: str, target: str, label: str) -> None:
        mark = "x" if lane.lower() == "done" else " "
        self.lanes.setdefault(lane, []).append(f"- [{mark}] [[{target}|{label}]]")
        self.save()

    def move(self, target: str, lane: str) -> None:
        card = None
        for name, cards in self.lanes.items():
            for line in list(cards):
                match = LINK.search(line)
                if match and match.group(1) == target:
                    cards.remove(line)
                    card = line
        if card is None:
            raise KeyError(target)
        mark = "x" if lane.lower() == "done" else " "
        card = re.sub(r"^- \[[ x]\]", f"- [{mark}]", card)
        self.lanes.setdefault(lane, []).append(card)
        self.save()
