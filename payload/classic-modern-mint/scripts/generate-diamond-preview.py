#!/usr/bin/env python3
"""Deterministic Diamond preview PNGs (Pillow, no Gtk/display).

Mirrors src/diamond/diamond.py geometry: 1280x860 dashboard above a
64px panel, ◆ button first, 4x3 large icon grid, search on top, NO
sidebar, 10-foot type. Renders both packs at 1920x1080:
  cmmint-diamond-classic.png  (System 7 platinum/ink)
  cmmint-diamond-flat.png     (Flat Modern fog/mist)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

APPS = [
    ("MarkSmith", "Mission Control · UIHub", "▦", "#0d6efd"),
    ("Popcorn", "Surfaces · runners", "◉", "#ffc107"),
    ("Sonic Terminal", "Host check · menu", "▶", "#0dcaf0"),
    ("Setup Stories", "One step at a time", "★", "#198754"),
    ("Files", "Home · Vault · Docs", "▤", "#0d6efd"),
    ("Chrome", "Web browser", "◎", "#dc3545"),
    ("Steam", "Games · HomeNook", "●", "#212529"),
    ("Firefox", "Web browser", "◐", "#ffc107"),
    ("Terminal", "Shell", ">_", "#212529"),
    ("Settings", "Cinnamon settings", "⚙", "#6c757d"),
    ("Software", "Software Manager", "⬇", "#198754"),
    ("Vault", "Documents · binders", "◆", "#0dcaf0"),
]
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans{}.ttf"]


def font(size, bold=False):
    for pat in FONT_DIRS:
        p = pat.format("-Bold" if bold else "")
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def centred(d, cx, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text((cx - w / 2, y), text, font=f, fill=fill)


def render(style, out):
    classic = style == "classic"
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), "#a8a8a8" if classic else "#dbeafe")
    d = ImageDraw.Draw(img)
    if classic:  # System 7 mono dither
        for y in range(0, H, 4):
            for x in range((y // 4) % 2 * 2, W, 4):
                d.point((x, y), "#8a8a8a")
        for i, c in enumerate(["#0d6efd", "#0dcaf0", "#198754", "#ffc107", "#dc3545"]):
            d.rectangle([W - 340 + i * 56, H - 180, W - 340 + i * 56 + 48, H - 132], fill=c)
    else:  # Flat gradient bands + faint GridCore grid
        top, bot = (13, 110, 253), (25, 135, 84)
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)],
                   fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
        for x in range(0, W, 40):
            d.line([(x, 0), (x, H)], fill=(255, 255, 255))
        for y in range(0, H, 40):
            d.line([(0, y), (W, y)], fill=(255, 255, 255))
        img = Image.blend(img, Image.new("RGB", (W, H), "#ffffff"), 0.82)
        d = ImageDraw.Draw(img)

    ink = "#000000" if classic else "#1d1d1f"
    muted = "#444444" if classic else "#6e6e73"
    surface = "#dddddd" if classic else "#f5f5f7"
    paper = "#ffffff"
    frame = "#000000" if classic else "#d1d1d6"
    radius = 0 if classic else 24

    # Dashboard 1280x860, bottom-left above the panel (as diamond.py).
    x0, y0, x1, y1 = 16, H - 64 - 860 - 16, 16 + 1280, H - 64 - 16
    if classic:
        d.rectangle([x0 + 8, y0 + 8, x1 + 8, y1 + 8], fill="#777777")
    else:
        d.rounded_rectangle([x0 + 4, y0 + 14, x1 + 4, y1 + 14], radius,
                            fill="#9db8d8")
    d.rounded_rectangle([x0, y0, x1, y1], radius, fill=surface,
                        outline=frame, width=3 if classic else 2)
    # Header (pinstripe Classic / fog Flat), title + close.
    hh = 108
    d.rounded_rectangle([x0, y0, x1, y0 + hh], radius, fill=paper if classic else surface)
    d.rectangle([x0, y0 + hh - radius, x1, y0 + hh], fill=paper if classic else surface)
    if classic:
        for yy in range(y0 + 8, y0 + hh - 8, 6):
            d.line([(x0 + 370, yy), (x1 - 110, yy)], fill="#bbbbbb", width=2)
        d.rectangle([x0 + 24, y0 + 22, x0 + 205, y0 + hh - 22], fill=paper)
    d.text((x0 + 32, y0 + 18), "◆ Diamond", font=font(46, True), fill=ink)
    d.text((x0 + 34, y0 + 72),
           "Classic Modern Mint" if classic else "Classic Modern Mint · Flat Modern",
           font=font(20), fill=muted)
    if classic:
        d.rectangle([x1 - 78, y0 + 24, x1 - 24, y0 + 78], fill=paper,
                    outline=ink, width=3)
        centred(d, x1 - 51, y0 + 32, "✕", font(34, True), "#dc3545")
    else:
        d.ellipse([x1 - 76, y0 + 26, x1 - 26, y0 + 76], fill="#ff5f57")
        centred(d, x1 - 51, y0 + 34, "✕", font(30, True), "#ffffff")
    d.line([(x0, y0 + hh), (x1, y0 + hh)], fill=frame, width=2)

    # Search (optional in the real dashboard; shown on).
    sx0, sy0, sx1, sy1 = x0 + 28, y0 + hh + 22, x1 - 28, y0 + hh + 88
    d.rounded_rectangle([sx0, sy0, sx1, sy1], 0 if classic else 33,
                        fill=paper if classic else "#e8e8ed",
                        outline=frame, width=2)
    d.text((sx0 + 28, sy0 + 14), "Search apps…", font=font(30), fill=muted)

    # 4x3 grid, no sidebar.
    gx0, gy0, gx1, gy1 = x0 + 28, sy1 + 22, x1 - 28, y1 - 58
    tw = (gx1 - gx0 - 3 * 20) / 4
    th = (gy1 - gy0 - 2 * 20) / 3
    for i, (name, sub, glyph, accent) in enumerate(APPS):
        cx = gx0 + (i % 4) * (tw + 20)
        cy = gy0 + (i // 4) * (th + 20)
        hot = i == 0
        d.rounded_rectangle([cx, cy, cx + tw, cy + th],
                            0 if classic else 20,
                            fill="#cfe2ff" if hot and classic else
                            "#e7f1ff" if hot else paper,
                            outline="#0d6efd" if hot else frame,
                            width=4 if hot else 2)
        gx, gy, gs = cx + tw / 2 - 40, cy + 14, 80
        d.rounded_rectangle([gx, gy, gx + gs, gy + gs],
                            0 if classic else 28, fill=accent,
                            outline=ink if classic else accent,
                            width=2 if classic else 1)
        gcol = "#212529" if accent in ("#ffc107", "#0dcaf0") else "#ffffff"
        centred(d, cx + tw / 2, gy + 12, glyph, font(48, True), gcol)
        centred(d, cx + tw / 2, cy + 102, name, font(28, True), ink)
        centred(d, cx + tw / 2, cy + 138, sub, font(17), muted)
    d.text((x0 + 28, y1 - 44), "Arrow keys + Enter, or click a tile. Esc closes.",
           font=font(19), fill=muted)

    # 64px panel: ◆ first, pins, tray + clock.
    py = H - 64
    d.rectangle([0, py, W, H], fill="#dddddd" if classic else "#f5f5f7")
    d.line([(0, py), (W, py)], fill=ink if classic else frame, width=3 if classic else 1)
    if classic:
        d.rectangle([10, py + 8, 118, H - 8], fill=paper, outline=ink, width=3)
    else:
        d.rounded_rectangle([10, py + 8, 118, H - 8], 24, fill="#0d6efd")
    centred(d, 64, py + 8, "◆", font(40, True), ink if classic else "#ffffff")
    for i, g in enumerate(["▦", "◉", "▶", "★"]):
        px = 138 + i * 68
        d.rounded_rectangle([px, py + 8, px + 56, H - 8],
                            0 if classic else 14, fill=paper,
                            outline=frame, width=2)
        centred(d, px + 28, py + 14, g, font(30, True), ink)
    d.text((W - 270, py + 16), "Tue 25 Dec  12:00",
           font=font(24, True), fill=ink)
    img.save(out)
    print(f"{out} {img.size[0]}x{img.size[1]} style={style}")


if __name__ == "__main__":
    here = Path(__file__).resolve().parents[1]
    targets = [here / "src/diamond", here]
    for style in ("classic", "flat"):
        for t in targets:
            t.mkdir(parents=True, exist_ok=True)
            render(style, t / f"cmmint-diamond-{style}.png")
