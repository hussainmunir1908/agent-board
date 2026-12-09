import re
import time
from contextlib import contextmanager
from pathlib import Path

FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
HANDOFF = re.compile(r"(?m)^- \d{4}-\d\d-\d\d \d\d:\d\d \u00b7 .*\n?")
STRAY = re.compile(r"(?mi)^(pr|branch|phase|status):.*\n?")


class Note:
    def __init__(self, path: Path):
        self.path = path

    @property
    def text(self) -> str:
        return self.path.read_text(encoding="utf-8")

    def meta(self) -> dict:
        match = FRONT.match(self.text)
        pairs = {}
        for line in (match.group(1) if match else "").splitlines():
            key, _, value = line.partition(":")
            pairs[key.strip()] = value.strip()
        return pairs

    def get(self, key: str, default: str = "") -> str:
        return self.meta().get(key, default)

    def set(self, key: str, value: str) -> None:
        text = self.text
        pattern = re.compile(rf"(?m)^{re.escape(key)}:.*$")
        if pattern.search(text.split("\n---\n", 1)[0]):
            text = pattern.sub(f"{key}: {value}", text, count=1)
        else:
            text = text.replace("\n---\n", f"\n{key}: {value}\n---\n", 1)
        self.path.write_text(text, encoding="utf-8")

    def section(self, name: str) -> str:
        match = re.search(rf"(?ms)^## {re.escape(name)}\n(.*?)(?=^## |\Z)", self.text)
        return match.group(1).strip() if match else ""

    def append(self, name: str, line: str) -> None:
        text = self.text
        match = re.search(rf"(?ms)^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text)
        if not match:
            self.path.write_text(text.rstrip() + f"\n\n## {name}\n\n{line}\n", encoding="utf-8")
            return
        body = match.group(1).rstrip()
        new = f"## {name}\n{body}\n{line}\n\n" if body else f"## {name}\n\n{line}\n\n"
        self.path.write_text(text[: match.start()] + new + text[match.end() :], encoding="utf-8")

    def open_questions(self) -> list[str]:
        return [ln for ln in self.section("Open questions").splitlines() if ln.startswith("- [ ]")]


def split(text: str) -> tuple[str, list[tuple[str, str]]]:
    head, *parts = re.split(r"(?m)^## ", text)
    sections = []
    for part in parts:
        title, _, body = part.partition("\n")
        sections.append((title.strip(), body))
    return head, sections


@contextmanager
def guard(note: Note, allowed: set[str]):
    """Let an agent change only the sections it owns; restore everything else."""
    original = note.text
    head, before = split(original)
    yield
    _, after = split(note.text)
    edited = dict(after)
    kept = []
    for title, body in before:
        if title in allowed and title in edited:
            clean = HANDOFF.sub("", STRAY.sub("", edited[title])).strip()
            body = f"\n{clean}\n\n" if clean else "\n"
        kept.append(f"## {title}\n{body}")
    note.path.write_text(head + "".join(kept), encoding="utf-8")


def stamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M")
