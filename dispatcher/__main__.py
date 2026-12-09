import argparse
import re
import sys
import time

from . import agents, config, setup
from .board import Board
from .notes import stamp
from .pipeline import Pipeline


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


def next_id(cfg: config.Config) -> str:
    numbers = [int(m.group(1)) for p in cfg.tasks.glob("T-*.md") if (m := re.match(r"T-(\d+)", p.name))]
    return f"T-{max(numbers, default=0) + 1:03d}"


def cmd_new(args, cfg: config.Config) -> None:
    tid = next_id(cfg)
    name = f"{tid}-{slug(args.title)}"
    template = (cfg.vault / "Templates" / "Task.md").read_text(encoding="utf-8")
    text = (
        template.replace("T-000", tid)
        .replace("title:\n", f"title: {args.title}\n", 1)
        .replace("repo:\n", f"repo: {cfg.repo['remote']}\n", 1)
        .replace("created:\n", f"created: {stamp()}\n", 1)
        .replace("{{title}}", args.title)
        .replace("## Spec\n", f"## Spec\n\n{args.spec}\n", 1)
    )
    cfg.tasks.mkdir(parents=True, exist_ok=True)
    (cfg.tasks / f"{name}.md").write_text(text, encoding="utf-8")
    lane = cfg.lanes[args.lane]
    Board(cfg.board).add(lane, f"Tasks/{name}", f"{tid} {args.title}")
    print(f"{tid} added to {lane}")


def cmd_run(args, cfg: config.Config) -> None:
    pipeline = Pipeline(cfg)
    while True:
        try:
            handled = pipeline.run()
            print(f"{stamp()} handled {handled} step(s)")
            pause = args.watch
        except agents.QuotaError as err:
            print(f"{stamp()} {err}; resuming in {cfg.quota_wait // 60} min")
            if not args.watch:
                raise SystemExit(2)
            pause = cfg.quota_wait
        if not args.watch:
            return
        time.sleep(pause)


def cmd_status(args, cfg: config.Config) -> None:
    board = Board(cfg.board)
    for lane, cards in board.lanes.items():
        print(f"{lane}: {len(cards)}")
        for target in board.targets(lane):
            print(f"  - {target}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="dispatcher")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="create a task card")
    new.add_argument("title")
    new.add_argument("--spec", required=True)
    new.add_argument("--lane", default="todo", choices=["backlog", "todo"])

    run = sub.add_parser("run", help="move tasks through the board until nothing is left to do")
    run.add_argument("--watch", type=int, metavar="SECONDS", help="keep polling the board")

    sub.add_parser("status", help="show lanes and cards")
    sub.add_parser("setup", help="create the Hermes profiles")
    mode = sub.add_parser("model", help="switch every agent between local and gemini")
    mode.add_argument("name", choices=["local", "gemini"])

    args = parser.parse_args(argv)
    cfg = config.load()
    if args.command == "setup":
        setup.profiles(cfg)
    elif args.command == "model":
        setup.use_model(cfg, args.name)
    else:
        {"new": cmd_new, "run": cmd_run, "status": cmd_status}[args.command](args, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
