"""Pixel characters as text grids, rendered to SVG."""
from pathlib import Path

BODY = [
    "m..........m",
    "mm........mm",
    "mmmmmmmmmmmm",
    "mmmmmmmmmmmm",
    "mmwwmmmmwwmm",
    "mmwkmmmmwkmm",
    "mmmmmmmmmmmm",
    "mmmmmkkmmmmm",
    ".MMMMMMMMMM.",
    ".MMMMMMMMMM.",
    ".MM..MM..MM.",
]

FORGE_HAT = ["..oooooooo..", ".oooooooooo.", "OOOOOOOOOOOO"]
LENS_FACE = {
    3: "mkkkkmmkkkkm",
    4: "mkddkmmkddkm",
    5: "mkdwkmmkdwkm",
    6: "mkkkkmmkkkkm",
}
SCOUT_PHONES = {
    2: "kmmmmmmmmmmk",
    3: "kkmmmmmmmmkk",
    4: "kkwwmmmmwwkk",
    5: "kkwkmmmmwkkk",
    6: "kkmmmmmmmmkk",
}

PALETTES = {
    "forge": {"m": "#2fd4b0", "M": "#1f9e82", "o": "#ff7a3d", "O": "#d9561f"},
    "lens": {"m": "#ffc93c", "M": "#d9a21a", "d": "#bfe3ff"},
    "scout": {"m": "#ff8fb8", "M": "#d9648f"},
}
COMMON = {"w": "#ffffff", "k": "#1b1b24"}


def grid(name: str) -> list[str]:
    rows = list(BODY)
    if name == "forge":
        rows[0:3] = FORGE_HAT
    elif name == "lens":
        for i, row in LENS_FACE.items():
            rows[i] = row
    elif name == "scout":
        for i, row in SCOUT_PHONES.items():
            rows[i] = row
    return rows


def svg(rows: list[str], palette: dict, px: int = 10) -> str:
    colors = {**COMMON, **palette}
    cells = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                cells.append(f'<rect x="{x * px}" y="{y * px}" width="{px}" height="{px}" fill="{colors[ch]}"/>')
    w, h = len(rows[0]) * px, len(rows) * px
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'shape-rendering="crispEdges">{"".join(cells)}</svg>'
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "vault" / "Assets"
    out.mkdir(parents=True, exist_ok=True)
    for name, palette in PALETTES.items():
        (out / f"{name}.svg").write_text(svg(grid(name), palette), encoding="utf-8")
        print(name)
