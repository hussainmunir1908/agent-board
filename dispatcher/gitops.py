import subprocess
from pathlib import Path

from .config import Config


def sh(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout.strip()


def prepare_branch(cfg: Config, branch: str) -> Path:
    wd = cfg.workdir
    if not wd.exists():
        wd.parent.mkdir(parents=True, exist_ok=True)
        sh(["gh", "repo", "clone", cfg.repo["remote"], str(wd)])
    base = cfg.repo["base"]
    sh(["git", "config", "--local", "credential.helper", "!gh auth git-credential"], wd)
    sh(["git", "fetch", "origin"], wd)
    sh(["git", "checkout", "-B", branch, f"origin/{base}"], wd)
    sh(["git", "clean", "-fd"], wd)
    return wd


def checkout(cfg: Config, branch: str) -> Path:
    wd = cfg.workdir
    sh(["git", "fetch", "origin"], wd)
    sh(["git", "checkout", "-B", branch, f"origin/{branch}"], wd)
    return wd


def pr_url(cfg: Config, branch: str) -> str:
    out = sh(["gh", "pr", "list", "--head", branch, "--state", "open", "--json", "url", "--jq", ".[0].url"], cfg.workdir)
    return out.strip()


def commit_pending(cfg: Config, message: str) -> None:
    if sh(["git", "status", "--porcelain"], cfg.workdir):
        sh(["git", "add", "-A"], cfg.workdir)
        sh(["git", "commit", "-m", message], cfg.workdir)


def ahead(cfg: Config, branch: str) -> int:
    base = cfg.repo["base"]
    return int(sh(["git", "rev-list", "--count", f"origin/{base}..{branch}"], cfg.workdir) or 0)


def push(cfg: Config, branch: str) -> None:
    sh(["git", "push", "-u", "origin", branch, "--force-with-lease"], cfg.workdir)


def open_pr(cfg: Config, branch: str, title: str, body: str) -> str:
    return sh(
        ["gh", "pr", "create", "--base", cfg.repo["base"], "--head", branch, "--title", title, "--body", body],
        cfg.workdir,
    )


def comment(cfg: Config, pr: str, body: str) -> None:
    sh(["gh", "pr", "comment", pr, "--body", body], cfg.workdir)


def summary(cfg: Config, branch: str) -> str:
    base = cfg.repo["base"]
    messages = sh(["git", "log", "--reverse", "--format=- %s", f"origin/{base}..{branch}"], cfg.workdir)
    files = sh(["git", "diff", "--stat", f"origin/{base}...{branch}"], cfg.workdir)
    return "\n".join(["Changes:", "", messages, "", "Files:", "", "```", files, "```"])
