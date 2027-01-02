#!/usr/bin/env python3
"""Generate CmMint Flat Modern icons: Material 3 outlined wght400, COLOUR.

Fred, 2026-12-29 / audit 2027-01-02: Classic is mono; Flat is the
colour/modern pack. Same Material Symbols wght400 mappings as Classic
(generate-material-icons.py into CmMint-Wireframe), recoloured per
category/keyword from the Bootstrap/modern palette (never the old
mono #3a3a3c), each non-symbolic glyph seated on a pale tint of its
own hue in a squircle tile. Symbolic icons stay plain outline (no
tile): Gtk symbolic recolouring / panel rendering would turn a tile
into a solid blob, exactly as in Classic — but the glyph is colour.

Regenerate after any Wireframe glyph/geometry change (window
controls, sidebar scale, pan triangles, storage) so Flat keeps
those fixes in colour instead of the pre-fix glyphs.

Tile/glyph geometry is computed from each icon's viewBox (Material
960 coords; the custom SnackShack shopfront is 24-unit). Stale files
from the pre-Material 147-icon set are removed so Flat names equal
Classic names. LICENSE/NOTICE carry over (same glyphs, same pin).
"""
import pathlib
import re
import shutil
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src/icons/CmMint-Wireframe"
DST = ROOT / "src/icons/CmMint-FlatModern"
# Bootstrap 5 + modern hues, dark enough to read on a pale tile.
PALETTE = ["#0d6efd", "#6610f2", "#6f42c1", "#d63384", "#dc3545",
           "#fd7e14", "#e6a817", "#198754", "#0ca678", "#0891b2"]
CATEGORY = {"apps": "#0d6efd", "places": "#e6a817",
            "mimetypes": "#6610f2", "devices": "#0ca678",
            "status": "#198754", "actions": "#6f42c1",
            "emblems": "#d63384"}
KEYWORDS = [
    (("battery", "charging"), "#198754"),
    (("network", "wifi", "wireless", "internet", "browser", "web"), "#0d6efd"),
    (("bluetooth",), "#6610f2"),
    (("audio", "volume", "music", "headphone", "microphone"), "#6f42c1"),
    (("power", "shutdown", "logout", "restart", "suspend", "error",
      "critical", "delete", "trash", "video", "camera-record"), "#dc3545"),
    (("folder", "directory", "warning", "star", "favorite", "favourite",
      "lock", "key", "bookmark"), "#e6a817"),
    (("image", "photo", "picture", "heart", "camera"), "#d63384"),
    (("mail", "message", "chat", "calendar", "home", "search",
      "document", "file", "text", "pdf"), "#0d6efd"),
    (("terminal", "code", "console", "download", "phone", "call",
      "check", "success"), "#198754"),
    (("clock", "time", "drive", "disk", "usb", "user", "person",
      "account", "settings", "preferences", "system"), "#0891b2"),
    (("upload", "share", "send"), "#fd7e14"),
]


def colour_for(rel: pathlib.Path) -> str:
    name = rel.name.lower()
    for words, colour in KEYWORDS:
        if any(w in name for w in words):
            return colour
    if rel.parent.name == "apps":  # vary app tiles, deterministically
        return PALETTE[zlib.crc32(name.encode()) % len(PALETTE)]
    return CATEGORY.get(rel.parent.name, "#0d6efd")


def tint(hex_colour: str, frac: float = 0.88) -> str:
    """Mix toward white: pale tile of the glyph hue."""
    rgb = [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * frac):02x}" for c in rgb)


def flatten(svg: str, symbolic: bool, colour: str) -> str:
    svg = svg.replace("#000000", colour).replace("#000", colour)
    if symbolic:
        return svg
    m = re.search(r"(<svg[^>]*>)(.*)(</svg>\s*)$", svg, re.S)
    vb = re.search(r'viewBox="([\d.\- ]+)"', svg)
    if not m or not vb:
        raise ValueError("unparseable svg")
    head, body, tail = m.groups()
    x, y, w, h = (float(v) for v in vb.group(1).split())
    cx, cy = x + w / 2, y + h / 2
    inset = 0.03125 * w
    tile = (f'<rect x="{x + inset:g}" y="{y + inset:g}" '
            f'width="{w - 2 * inset:g}" height="{h - 2 * inset:g}" '
            f'rx="{0.21875 * w:g}" fill="{tint(colour)}" '
            f'stroke="{tint(colour, 0.62)}" stroke-width="{0.025 * w:g}"/>')
    glyph = (f'<g transform="translate({cx:g} {cy:g}) scale(0.78) '
             f'translate({-cx:g} {-cy:g})">')
    return f"{svg[:m.start(1)]}{head}{tile}{glyph}{body}</g>{tail}"


def main() -> None:
    if not SRC.is_dir():
        raise SystemExit(f"classic icon source missing: {SRC}")
    if DST.exists():
        shutil.rmtree(DST)  # no stale pre-Material names survive
    count = symbolic = 0
    for src in sorted(SRC.rglob("*.svg")):
        dst = DST / src.relative_to(SRC)
        dst.parent.mkdir(parents=True, exist_ok=True)
        is_symbolic = src.name.endswith("-symbolic.svg")
        dst.write_text(flatten(src.read_text(), is_symbolic,
                                   colour_for(src.relative_to(SRC))))
        count += 1
        symbolic += is_symbolic
    index = (SRC / "index.theme").read_text()
    index = index.replace("Name=CmMint System 1 wireframe",
                          "Name=CmMint Flat Modern")
    index = index.replace(
        "Comment=Material Symbols wght400 (mono) on System 1 wireframe: "
        "light black outline, white fill, 1-bit",
        "Comment=Material Symbols wght400 in colour, flat squircle tiles; "
        "symbolic plain colour outline")
    (DST / "index.theme").write_text(index)
    for extra in ("LICENSE-Material-Symbols.txt", "NOTICE.txt"):
        if (SRC / extra).is_file():
            shutil.copyfile(SRC / extra, DST / extra)
    print(f"flat icons: {count} colour svg ({symbolic} symbolic, no tile) -> {DST}")


if __name__ == "__main__":
    main()
