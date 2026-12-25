#!/usr/bin/env python3
"""Generate CmMint installer-hero overlay assets (deterministic, Pillow).

GridCore block styling, same language as the Sonic/Ventoy skin
(cli/sonic/assets/ventoy-skin): teletext 40x25 grid, Bootstrap 5 palette,
2x3 block-glyph mosaic, PressStart2P headings at 10-foot sizes.
Classic Modern (System 7) is the default hero; Flat Modern is the
opt-in alternative. Outputs under src/installer-hero/ plus the preview
at the payload root. No ISO is modified: these are capsule overlays
staged by scripts/apply-installer-hero.sh (see docs/INSTALLER-HERO.md).

Usage: generate-installer-hero.py [PressStart2P-Regular.ttf]
Font search: argv, $CMMINT_PRESS_START_2P, Depot pin, DejaVu fallback.
"""
import os
import random
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "src" / "installer-hero"

# Bootstrap 5 palette (Fred, 2026-12-24) — identical to Ventoy skin.
PRIMARY = (13, 110, 253)     # #0d6efd
SECONDARY = (108, 117, 125)  # #6c757d
SUCCESS = (25, 135, 84)      # #198754
INFO = (13, 202, 240)        # #0dcaf0
WARNING = (255, 193, 7)      # #ffc107
DANGER = (220, 53, 69)       # #dc3545
LIGHT = (248, 249, 250)      # #f8f9fa
DARK = (33, 37, 41)          # #212529
GRID = (52, 58, 64)
PALETTE = [PRIMARY, SUCCESS, INFO, WARNING, DANGER, SECONDARY, LIGHT]
# System 7 tokens (config/system7-theme.toml)
PAPER, PLATINUM, INK, SHADOW, PATTERN = (
    (255, 255, 255), (221, 221, 221), (0, 0, 0), (119, 119, 119),
    (168, 168, 168))

PHASES = [
    ("01-try", "TRY", "▶", INFO,
     ["Boot the stick, pick Classic Modern Mint",
      "Start Linux Mint — nothing is installed",
      "Check display, Wi-Fi and your files"]),
    ("02-install", "INSTALL", "★", WARNING,
     ["Only on the target machine, backup first",
      "Language, keyboard, codecs, your disk choice",
      "CmMint hero rides along in the capsule"]),
    ("03-first-run", "FIRST RUN", "◊", SUCCESS,
     ["Classic System 7 default, Flat opt-in",
      "Diamond dashboard, no sidebar, 10-foot type",
      "Popcorn panel and Sonic Terminal ready"]),
]


def _font_path():
    cands = [sys.argv[1] if len(sys.argv) > 1 else "",
             os.environ.get("CMMINT_PRESS_START_2P", ""),
             str(Path.home() / "Code/Depot/fonts/press-start-2p"
                 / "PressStart2P-Regular.ttf"),
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    return next(p for p in cands if p and Path(p).exists())


PRESS = _font_path()
BODY = next(p for p in (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
    if Path(p).exists())
BODY_BOLD = BODY.replace("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")


def press(size):
    return ImageFont.truetype(PRESS, size)


def body(size, bold=False):
    return ImageFont.truetype(BODY_BOLD if bold else BODY, size)


def mosaic(d, x, y, cols, rows, cell, seed=7):
    """Teletext-style 2x3 block glyphs (same as Ventoy generate_theme)."""
    rng = random.Random(seed)
    for r in range(rows):
        for c in range(cols):
            colour = PALETTE[rng.randrange(len(PALETTE))]
            bits = rng.randrange(1, 64)
            bw, bh = cell // 2, cell // 3
            for i in range(6):
                if bits >> i & 1:
                    bx, by = x + c * cell + (i % 2) * bw, y + r * cell + (i // 2) * bh
                    d.rectangle([bx, by, bx + bw - 1, by + bh - 1], fill=colour)


def gridcore_bg(w=1920, h=1080):
    img = Image.new("RGB", (w, h), DARK)
    d = ImageDraw.Draw(img)
    for c in range(41):
        x = c * w // 40
        d.line([(x, 0), (x, h)], fill=GRID)
    for r in range(26):
        y = r * h // 25
        d.line([(0, y), (w, y)], fill=GRID)
    mosaic(d, 0, h - 48, 80, 1, 24, seed=5)
    for y in range(0, h, 4):  # scanlines, as Ventoy background
        d.line([(0, y), (w, y)], fill=(22, 25, 28))
    return img


def block_diamond(d, cx, cy, cell=36):
    """◆ Diamond mark built from GridCore blocks, Bootstrap colours."""
    rows = [1, 3, 5, 7, 5, 3, 1]
    cols = [PRIMARY, INFO, SUCCESS, WARNING, DANGER, PRIMARY, INFO]
    for r, n in enumerate(rows):
        for i in range(n):
            x = cx + (i - (n - 1) / 2) * cell
            y = cy + (r - 3) * cell
            d.rectangle([x - cell // 2 + 2, y - cell // 2 + 2,
                         x + cell // 2 - 2, y + cell // 2 - 2], fill=cols[r])


def phase_strip(d, x, y, w, h=92, dark=True):
    labels = [("▶ TRY", INFO), ("★ INSTALL", WARNING), ("◊ FIRST RUN", SUCCESS)]
    seg = w // 3
    for i, (label, colour) in enumerate(labels):
        x0 = x + i * seg
        d.rectangle([x0, y, x0 + seg - 8, y + h],
                    fill=DARK if dark else PAPER, outline=colour, width=6)
        d.text((x0 + seg // 2 - 4, y + h // 2), label, font=press(30),
               fill=colour if dark else INK, anchor="mm")
        if i < 2:
            d.text((x0 + seg - 4, y + h // 2), "›", font=press(36),
                   fill=LIGHT if dark else INK, anchor="mm")


def wallpaper(style):
    classic = style == "classic"
    img = gridcore_bg() if classic else Image.new("RGB", (1920, 1080), LIGHT)
    d = ImageDraw.Draw(img)
    if not classic:  # Flat Modern: primary->success band + faint grid
        for y in range(1080):
            t = y / 1080
            d.line([(0, y), (1920, y)], fill=tuple(
                int(PRIMARY[i] + (SUCCESS[i] - PRIMARY[i]) * t)
                for i in range(3)))
        img = Image.blend(img, Image.new("RGB", (1920, 1080), PAPER), 0.82)
        d = ImageDraw.Draw(img)
        for x in range(0, 1920, 48):
            d.line([(x, 0), (x, 1080)], fill=(219, 234, 254))
        for y in range(0, 1080, 48):
            d.line([(0, y), (1920, y)], fill=(219, 234, 254))
    ink = LIGHT if classic else INK
    # Hero card: System 7 platinum window (hard shadow) / Flat rounded.
    x0, y0, x1, y1 = 120, 130, 1320, 800
    if classic:
        d.rectangle([x0 + 14, y0 + 14, x1 + 14, y1 + 14], fill=SHADOW)
        d.rectangle([x0, y0, x1, y1], fill=PLATINUM, outline=INK, width=4)
        d.rectangle([x0, y0, x1, y0 + 64], fill=PAPER, outline=INK, width=4)
        d.rectangle([x0 + 18, y0 + 18, x0 + 46, y0 + 46],
                    outline=INK, width=4)  # System 7 close box
        for i in range(3):
            d.line([(x0 + 70, y0 + 22 + i * 10), (x1 - 24, y0 + 22 + i * 10)],
                   fill=INK, width=3)
        card_ink, sub = INK, (68, 68, 68)
    else:
        d.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=PAPER,
                            outline=(209, 209, 214), width=3)
        card_ink, sub = INK, (110, 110, 115)
    d.text((x0 + 64, y0 + 120), "CLASSIC", font=press(64), fill=card_ink)
    d.text((x0 + 64, y0 + 205), "MODERN MINT", font=press(64), fill=PRIMARY)
    d.text((x0 + 64, y0 + 310),
           "Classic Modern (System 7) by default." if classic
           else "Flat Modern, the opt-in alternative.",
           font=body(38, bold=True), fill=card_ink)
    d.text((x0 + 64, y0 + 372),
           "GridCore blocks · Bootstrap colours · 10-foot type",
           font=body(32), fill=sub)
    mosaic(d, x0 + 64, y0 + 450, 12, 2, 42, seed=11 if classic else 23)
    block_diamond(d, 1620, 420, cell=44)
    d.text((1620, 640), "◊ DIAMOND", font=press(28), fill=ink, anchor="ma")
    d.text((1620, 700), "POPCORN PANEL", font=press(20),
           fill=WARNING if classic else SECONDARY, anchor="ma")
    phase_strip(d, 120, 870, 1680, dark=classic)
    return img


def splash():
    img = gridcore_bg()
    d = ImageDraw.Draw(img)
    block_diamond(d, 960, 360, cell=48)
    d.text((960, 580), "CLASSIC MODERN MINT", font=press(52),
           fill=LIGHT, anchor="ma")
    d.text((960, 670), "★ GRIDCORE ★ TRY · INSTALL · FIRST RUN ★",
           font=press(22), fill=INFO, anchor="ma")
    # Progress blocks: filled = booted, outline = still to come.
    for i, colour in enumerate(PALETTE[:7]):
        x = 960 - 7 * 34 + i * 68
        if i < 4:
            d.rectangle([x, 780, x + 52, 832], fill=colour)
        else:
            d.rectangle([x, 780, x + 52, 832], outline=colour, width=5)
    return img


def panel(slug, title, glyph, colour, lines):
    img = gridcore_bg(1280, 720)
    d = ImageDraw.Draw(img)
    mosaic(d, 36, 30, 6, 2, 36, seed=sum(slug.encode()) % 97)
    mosaic(d, 1280 - 36 - 6 * 36, 30, 6, 2, 36, seed=sum(slug.encode()) % 89)
    d.text((640, 150), f"{glyph} {title}", font=press(54),
           fill=colour, anchor="ma")
    d.rectangle([140, 280, 1140, 560], fill=PLATINUM, outline=INK, width=4)
    d.rectangle([154, 294, 1154, 574], outline=SHADOW, width=4)
    for i, line in enumerate(lines):
        d.text((200, 330 + i * 78), f"▸ {line}", font=body(32, bold=True),
               fill=INK)
    d.text((640, 610), "CLASSIC MODERN MINT · GRIDCORE",
           font=press(18), fill=LIGHT, anchor="ma")
    return img


def logo():
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    block_diamond(ImageDraw.Draw(img), 256, 256, cell=64)
    return img


def preview(panels):
    img = gridcore_bg()
    d = ImageDraw.Draw(img)
    d.text((960, 36), "CMMINT INSTALLER HERO", font=press(44),
           fill=LIGHT, anchor="ma")
    d.text((960, 108), "TRY ▶ INSTALL ▶ FIRST RUN · GRIDCORE BLOCKS",
           font=press(20), fill=INFO, anchor="ma")
    for i, p in enumerate(panels):
        thumb = p.resize((560, 315))
        x = 60 + i * 600
        img.paste(thumb, (x, 190))
        d.rectangle([x, 190, x + 560, 505], outline=LIGHT, width=4)
    wall = wallpaper("classic").resize((860, 460))
    img.paste(wall, (60, 565))
    d.rectangle([60, 565, 920, 1025], outline=WARNING, width=4)
    d.text((490, 522), "WALLPAPER / SPLASH HERO", font=press(18),
           fill=WARNING, anchor="ma")
    flat = wallpaper("flat").resize((860, 460))
    img.paste(flat, (1000, 565))
    d.rectangle([1000, 565, 1860, 1025], outline=INFO, width=4)
    d.text((1430, 522), "FLAT MODERN ALTERNATIVE", font=press(18),
           fill=INFO, anchor="ma")
    return img


def main():
    for sub in ("wallpaper", "splash", "panels", "logo",
                "plymouth/cmmint-hero",
                "ubiquity-slideshow/images"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    wallpaper("classic").save(
        OUT / "wallpaper/cmmint-hero-classic-1920x1080.png")
    wallpaper("flat").save(OUT / "wallpaper/cmmint-hero-flat-1920x1080.png")
    splash().save(OUT / "splash/cmmint-splash-1920x1080.png")
    shutil.copy2(OUT / "splash/cmmint-splash-1920x1080.png",
                 OUT / "plymouth/cmmint-hero/background.png")
    logo().save(OUT / "logo/cmmint-block-logo.png")
    shutil.copy2(OUT / "logo/cmmint-block-logo.png",
                 OUT / "plymouth/cmmint-hero/logo.png")
    panels = []
    for slug, title, glyph, colour, lines in PHASES:
        p = panel(slug, title, glyph, colour, lines)
        p.save(OUT / f"panels/{slug}.png")
        shutil.copy2(OUT / f"panels/{slug}.png",
                     OUT / f"ubiquity-slideshow/images/{slug}.png")
        panels.append(p)
    preview(panels).save(HERE / "cmmint-installer-hero-preview.png")
    print(f"installer-hero assets written under {OUT} (font: {PRESS})")


if __name__ == "__main__":
    main()
