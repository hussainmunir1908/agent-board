import json
import subprocess
import urllib.request
from pathlib import Path

from . import agents, config
from .config import ROOT, Config

PROFILES = ROOT / "config" / "profiles"


def hermes(*args: str) -> str:
    proc = subprocess.run([agents.hermes_bin(), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"hermes {' '.join(args)}: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout


def profile_home(name: str) -> Path:
    return Path(hermes("-p", name, "config", "path").strip()).parent


def read_key() -> str:
    env = ROOT / ".env"
    for line in env.read_text(encoding="utf-8").splitlines() if env.exists() else []:
        if line.startswith("GEMINI_API_KEY="):
            value = line.split("=", 1)[1].strip().strip("\"'")
            if value:
                return f"GEMINI_API_KEY={value}"
    return ""


KANBAN = "https://github.com/mgmeyers/obsidian-kanban/releases/download/2.0.51"


def plugin(cfg: Config) -> None:
    folder = cfg.vault / ".obsidian" / "plugins" / "obsidian-kanban"
    for name in ("main.js", "styles.css"):
        target = folder / name
        if not target.exists():
            urllib.request.urlretrieve(f"{KANBAN}/{name}", target)
    print("kanban plugin ready")


def profiles(cfg: Config) -> None:
    existing = hermes("profile", "list")
    key = read_key()
    for agent in cfg.agents:
        src = PROFILES / agent
        description = (src / "description.txt").read_text(encoding="utf-8").strip()
        if f" {agent} " not in existing:
            hermes("profile", "create", agent, "--no-alias", "--no-credentials", "--description", description)
        home = profile_home(agent)
        (home / "SOUL.md").write_text((src / "SOUL.md").read_text(encoding="utf-8"), encoding="utf-8")
        if key:
            env = home / ".env"
            lines = [ln for ln in env.read_text(encoding="utf-8").splitlines() if not ln.startswith("GEMINI_API_KEY=")] if env.exists() else []
            env.write_text("\n".join([*lines, key]) + "\n", encoding="utf-8")
        print(f"profile ready: {agent}")
    plugin(cfg)


def use_model(cfg: Config, name: str) -> None:
    preset = dict(config.models()[name])
    fallbacks = [
        {"provider": preset["provider"], "model": model} for model in preset.pop("fallbacks", [])
    ]
    for agent in cfg.agents:
        for key, value in preset.items():
            hermes("-p", agent, "config", "set", f"model.{key}", str(value))
        if name == "gemini":
            try:
                hermes("-p", agent, "config", "unset", "model.base_url")
            except RuntimeError as err:
                if "not set" not in str(err):
                    raise
        hermes("-p", agent, "config", "set", "fallback_providers", json.dumps(fallbacks))
        print(f"{agent}: {name}")
