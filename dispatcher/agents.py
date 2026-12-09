import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .config import ROOT, Config

_last_call = 0.0


QUOTA = re.compile(r"429|RESOURCE_EXHAUSTED|quota|rate.?limit", re.I)


class AgentError(RuntimeError):
    pass


class QuotaError(AgentError):
    pass


def hermes_bin() -> str:
    found = shutil.which("hermes")
    if found:
        return found
    return str(Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / "bin" / "hermes.exe")


def run(agent: str, prompt: str, cwd: Path, cfg: Config, label: str) -> str:
    global _last_call
    spec = cfg.agents[agent]
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    env = {**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1", "GIT_TERMINAL_PROMPT": "0"}
    last = ""
    for attempt in range(1, cfg.retries + 1):
        pause = cfg.throttle - (time.time() - _last_call)
        if pause > 0:
            time.sleep(pause)
        _last_call = time.time()
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
            tmp.write(prompt)
        cmd = [
            hermes_bin(), "-p", agent, "chat", "-Q", "--oneshot", "--yolo",
            "-t", spec["toolsets"],
            "--max-turns", str(spec["max_turns"]),
            "--run-budget", str(spec["budget_seconds"]),
            "--in", str(cwd),
            "--query-file", tmp.name,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        os.unlink(tmp.name)
        last = (proc.stdout or "") + (proc.stderr or "")
        (logs / f"{label}.log").write_text(last, encoding="utf-8")
        if proc.returncode == 0:
            return proc.stdout.strip()
        limited = bool(QUOTA.search(last))
        if attempt < cfg.retries:
            time.sleep(65 if limited else 30 * attempt)
        elif limited:
            raise QuotaError(f"{agent}: model quota exhausted")
    raise AgentError(f"{agent} failed after {cfg.retries} attempts: {last.strip()[-300:]}")
