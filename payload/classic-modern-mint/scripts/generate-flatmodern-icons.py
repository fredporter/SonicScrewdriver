#!/usr/bin/env python3
"""Generate CmMint Flat Modern flat icon variant.

Derives from our own CmMint-Wireframe geometric set (same 147 names):
softens ink/platinum to flat-modern greys, keeps the sparing
Bootstrap accent, and seats each glyph on a white squircle tile
(macOS-like flat app-icon treatment, original artwork only).
Writes src/icons/CmMint-FlatModern/{scalable/<ctx>,index.theme}.
Inherits Papirus,hicolor so uncovered names fall back gracefully.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src/icons/CmMint-Wireframe"
DST = ROOT / "src/icons/CmMint-FlatModern"

# flat palette swap: hard mono -> soft flat greys, accents unchanged
SWAP = {
    "#000000": "#3a3a3c", "#000": "#3a3a3c",
    "#dddddd": "#e8e8ed", "#bbbbbb": "#d1d1d6", "#777777": "#aeaeb2",
}
TILE = ('<rect x="2" y="2" width="60" height="60" rx="14" '
        'fill="#ffffff" stroke="#d1d1d6" stroke-width="1.5"/>')


def flatten(svg: str) -> str:
    for old, new in SWAP.items():
        svg = svg.replace(old, new)
    m = re.match(r"(<svg[^>]*>)(.*)(</svg>\s*)$", svg, re.S)
    if not m:
        raise ValueError("unparseable svg")
    head, body, tail = m.groups()
    # glyph scaled into the tile with breathing room
    return (f"{head}{TILE}"
            f'<g transform="translate(7 7) scale(0.78125)">{body}</g>{tail}')


def main() -> None:
    if not SRC.is_dir():
        raise SystemExit(f"classic icon source missing: {SRC}")
    count = 0
    for src in sorted(SRC.rglob("*.svg")):
        dst = DST / src.relative_to(SRC)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(flatten(src.read_text()))
        count += 1
    index = (SRC / "index.theme").read_text()
    index = index.replace("Name=CmMint System 7", "Name=CmMint Flat Modern")
    index = index.replace(
        "Comment=Flattened monochrome System 7 style icons, sparing Bootstrap accents",
        "Comment=Flat modern squircle icons, Bootstrap/GridCore accents")
    DST.mkdir(parents=True, exist_ok=True)
    (DST / "index.theme").write_text(index)
    print(f"flat icons: {count} svg -> {DST}")


if __name__ == "__main__":
    main()
