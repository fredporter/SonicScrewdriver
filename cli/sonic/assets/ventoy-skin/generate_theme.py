#!/usr/bin/env python3
"""Generate GridCore uCode Terminal Ventoy theme assets.

Teletext 40x25 grid, Bootstrap 5 palette, block-glyph mosaic.
Outputs background.png, menu box slices, selection slices, preview.png.
Font: PressStart2P (OFL) passed as argv[1]; out dir argv[2].
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = sys.argv[1]
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
# Bootstrap 5 palette (Fred, 2026-12-24)
PRIMARY = (13, 110, 253)    # #0d6efd
SECONDARY = (108, 117, 125) # #6c757d
SUCCESS = (25, 135, 84)     # #198754
INFO = (13, 202, 240)       # #0dcaf0
WARNING = (255, 193, 7)     # #ffc107
DANGER = (220, 53, 69)      # #dc3545
LIGHT = (248, 249, 250)     # #f8f9fa
DARK = (33, 37, 41)         # #212529
BG = DARK
GRID = (52, 58, 64)         # dark/secondary midpoint for grid lines
PALETTE = [PRIMARY, SUCCESS, INFO, WARNING, DANGER, SECONDARY, LIGHT]


def font(size):
    return ImageFont.truetype(FONT, size)


def block_mosaic(draw, x, y, cols, rows, cell, seed=7):
    """Teletext-style 2x3 block glyphs."""
    rng = random.Random(seed)
    for r in range(rows):
        for c in range(cols):
            colour = PALETTE[rng.randrange(len(PALETTE))]
            bits = rng.randrange(1, 64)
            bw, bh = cell // 2, cell // 3
            for i in range(6):
                if bits >> i & 1:
                    bx = x + c * cell + (i % 2) * bw
                    by = y + r * cell + (i // 2) * bh
                    draw.rectangle([bx, by, bx + bw - 1, by + bh - 1], fill=colour)


def background():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # 40x25 teletext grid
    for c in range(41):
        x = c * W // 40
        d.line([(x, 0), (x, H)], fill=GRID)
    for r in range(26):
        y = r * H // 25
        d.line([(0, y), (W, y)], fill=GRID)
    # header band rows 0-2
    d.rectangle([0, 0, W, 3 * H // 25], fill=DARK)
    block_mosaic(d, 24, 18, 6, 2, 42, seed=11)
    block_mosaic(d, W - 24 - 6 * 42, 18, 6, 2, 42, seed=23)
    d.text((W // 2, 30), "CLASSIC MODERN MINT", font=font(44),
           fill=LIGHT, anchor="ma")
    d.text((W // 2, 92), "★ GRIDCORE TERMINAL ★ uCODE MODE 7 ★",
           font=font(20), fill=INFO, anchor="ma")
    # footer glyph strip
    block_mosaic(d, 0, H - 48, 80, 1, 24, seed=5)
    # scanlines
    for y in range(0, H, 4):
        d.line([(0, y), (W, y)], fill=(22, 25, 28))
    img.save(OUT / "background.png")
    return img


def slices(prefix, edge, fill, corner=None):
    """GRUB pixmap style slices: 16px border."""
    corner = corner or edge
    n = 16
    def save(name, size, painter):
        img = Image.new("RGBA", size, (0, 0, 0, 0))
        painter(ImageDraw.Draw(img), size)
        img.save(OUT / f"{prefix}_{name}.png")
    save("c", (n, n), lambda d, s: d.rectangle([0, 0, s[0], s[1]], fill=fill))
    save("n", (n, n), lambda d, s: (d.rectangle([0, 0, s[0], s[1]], fill=fill),
                                    d.rectangle([0, 0, s[0], 3], fill=edge)))
    save("s", (n, n), lambda d, s: (d.rectangle([0, 0, s[0], s[1]], fill=fill),
                                    d.rectangle([0, s[1] - 4, s[0], s[1]], fill=edge)))
    save("w", (n, n), lambda d, s: (d.rectangle([0, 0, s[0], s[1]], fill=fill),
                                    d.rectangle([0, 0, 3, s[1]], fill=edge)))
    save("e", (n, n), lambda d, s: (d.rectangle([0, 0, s[0], s[1]], fill=fill),
                                    d.rectangle([s[0] - 4, 0, s[0], s[1]], fill=edge)))
    for name, cx, cy in (("nw", 0, 0), ("ne", 1, 0), ("sw", 0, 1), ("se", 1, 1)):
        def paint(d, s, cx=cx, cy=cy):
            d.rectangle([0, 0, s[0], s[1]], fill=fill)
            d.rectangle([0 if cx == 0 else s[0] - 4, 0,
                         3 if cx == 0 else s[0], s[1]], fill=edge)
            d.rectangle([0, 0 if cy == 0 else s[1] - 4,
                         s[0], 3 if cy == 0 else s[1]], fill=edge)
            d.rectangle([0 if cx == 0 else s[0] - 8, 0 if cy == 0 else s[1] - 8,
                         7 if cx == 0 else s[0], 7 if cy == 0 else s[1]], fill=corner)
        save(name, (n, n), paint)


def preview(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    x, y, w, h = int(W * .14), int(H * .24), int(W * .72), int(H * .52)
    d.rectangle([x, y, x + w, y + h], fill=DARK, outline=PRIMARY, width=4)
    d.rectangle([x, y, x + w, y + 8], fill=PRIMARY)
    items = [
        ("▶ TRY CLASSIC MODERN MINT", True),
        ("★ INSTALL CLASSIC MODERN MINT", False),
        ("◊ INSPECT THIS PC", False),
        ("♪ F6 SONIC TERMINAL", False),
    ]
    iy = y + 60
    for text, selected in items:
        if selected:
            d.rectangle([x + 24, iy - 14, x + w - 24, iy + 52], fill=PRIMARY)
            d.text((x + 48, iy), text, font=font(28), fill=LIGHT)
        else:
            d.text((x + 48, iy), text, font=font(28), fill=LIGHT)
        iy += 110
    d.text((x + 24, y + h - 56), "▲▼ SELECT  ▶ BOOT  ◀ BACK  ★ F6 SONIC TERMINAL",
           font=font(18), fill=WARNING)
    d.text((int(W * .05), int(H * .88)),
           "CmMint capsule: /classic-modern-mint — reversible post-install",
           font=font(16), fill=INFO)
    img.save(OUT / "preview.png")


if __name__ == "__main__":
    bg = background()
    slices("menu", PRIMARY, DARK + (235,), corner=WARNING)
    slices("select", PRIMARY, PRIMARY + (255,), corner=WARNING)
    slices("terminal_box", INFO, DARK + (220,), corner=DANGER)
    preview(bg)
    print("assets:", sorted(p.name for p in OUT.iterdir()))
