"""Screenshot the Obsidian window: once, or every time the board changes."""
import argparse
import ctypes
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()


def find_window(fragment: str) -> int:
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.lower()
            if fragment.lower() in title and not (title.startswith("settings") and not fragment.lower().startswith("settings")):
                found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    if not found:
        raise SystemExit(f"no window matching {fragment!r}")
    return found[0]


KEYS = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10}


def click(fragment: str, x: int, y: int, mods: tuple = ()) -> None:
    hwnd = find_window(fragment)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.SetCursorPos(rect.left + x, rect.top + y)
    keys = [KEYS[name] for name in mods]
    for key in keys:
        user32.keybd_event(key, 0, 0, 0)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)
    for key in reversed(keys):
        user32.keybd_event(key, 0, 2, 0)


def shot(fragment: str, target: Path, scroll: tuple | None = None) -> None:
    hwnd = find_window(fragment)
    user32.ShowWindow(hwnd, 3)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.6)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    if scroll:
        user32.SetCursorPos(rect.left + scroll[0], rect.top + scroll[1])
        user32.mouse_event(0x0800, 0, 0, ctypes.c_ulong(-120 * 40 & 0xFFFFFFFF).value, 0)
        user32.SetCursorPos(rect.left + 700, rect.top + 900)
        time.sleep(0.8)
    image = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)
    print(target)


def newest(folder: Path) -> float:
    return max((p.stat().st_mtime for p in folder.rglob("*.md") if ".obsidian" not in p.parts), default=0)


def watch(fragment: str, vault: Path, out: Path, settle: float, gap: float, scroll: tuple | None) -> None:
    seen, count, last = newest(vault), 0, 0.0
    while True:
        time.sleep(1)
        if newest(vault) == seen or time.time() - last < gap:
            continue
        time.sleep(settle)
        seen, last, count = newest(vault), time.time(), count + 1
        shot(fragment, out / f"{count:02d}-{time.strftime('%H%M%S')}.png", scroll)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", default="Obsidian")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--watch", type=Path, help="vault folder to watch")
    parser.add_argument("--gap", type=float, default=20, help="minimum seconds between captures")
    parser.add_argument("--settle", type=float, default=4)
    parser.add_argument("--click", help="X,Y inside the window to click first")
    parser.add_argument("--scroll", help="X,Y of a pane to scroll to the bottom before each capture")
    parser.add_argument("--mod", help="modifier keys for the click, e.g. ctrl+alt")
    args = parser.parse_args()
    if args.click:
        click(args.window, *map(int, args.click.split(",")), tuple(args.mod.split("+")) if args.mod else ())
        time.sleep(1.5)
    if args.watch:
        scroll = tuple(map(int, args.scroll.split(','))) if args.scroll else None
        watch(args.window, args.watch, args.out, args.settle, args.gap, scroll)
    else:
        shot(args.window, args.out)
