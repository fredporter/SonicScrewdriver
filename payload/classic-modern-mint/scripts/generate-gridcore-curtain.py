#!/usr/bin/env python3
"""Generate the CmMint gridcore loader curtain assets.

Plymouth script theme background (1920x1080, scaled by the script to
the display) + block-bar tiles. Aesthetic: 40x25 teletext grid,
1-bit wireframe grammar (black / white / grey only), Classic Modern
gem, Chicago-style title, monospace footer. Matches the v1.1
wireframe desktop the live session applies after the curtain lifts.

Outputs (into src/plymouth/gridcore/):
  background.png  frame, gem, title, footer (progress bar is drawn
                  live by gridcore.script over the LOADING row)
  block-on.png    filled progress block  (white, black keyline)
  block-off.png   empty progress block   (grey outline on black)

  generate-gridcore-curtain.py [--preview PATH]
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow required (python3-pil)")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "src", "plymouth", "gridcore")
W, H = 1920, 1080
BLACK, WHITE, GREY, DARK = (0, 0, 0), (255, 255, 255), (160, 160, 160), (64, 64, 64)

TITLE_FONTS = [
    os.path.expanduser("~/.local/share/fonts/ChicagoFLF.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
MONO_FONTS = [
    "/usr/share/fonts/truetype/ubuntu/UbuntuMono[wght].ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def centred(draw, cx, y, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    draw.text((cx - (box[2] - box[0]) / 2 - box[0], y), text, font=fnt, fill=fill)
    return box[3] - box[1]


def checker_strip(draw, x0, x1, y, sq=18):
    x, i = x0, 0
    while x < x1:
        if i % 2 == 0:
            draw.rectangle([x, y, min(x + sq, x1), y + sq], fill=WHITE)
        x += sq
        i += 1


def gem(draw, cx, cy, r):
    """Classic Modern diamond: crown, table, pavilion facets, outline only."""
    top_y, girdle_y, tip_y = cy - r * 0.62, cy - r * 0.18, cy + r
    tl, tr = cx - r * 0.78, cx + r * 0.78
    gl, gr = cx - r, cx + r
    table_l, table_r = cx - r * 0.38, cx + r * 0.38
    outline = [(tl, top_y), (tr, top_y), (gr, girdle_y), (cx, tip_y), (gl, girdle_y)]
    draw.polygon(outline, outline=WHITE, width=7)
    draw.line([(gl, girdle_y), (gr, girdle_y)], fill=WHITE, width=5)
    draw.line([(table_l, top_y), (table_l - r * 0.18, girdle_y)], fill=GREY, width=4)
    draw.line([(table_r, top_y), (table_r + r * 0.18, girdle_y)], fill=GREY, width=4)
    draw.line([(cx, girdle_y), (cx, tip_y)], fill=GREY, width=4)
    draw.line([(gl, girdle_y), (cx - r * 0.34, tip_y - r * 0.42)], fill=DARK, width=3)
    draw.line([(gr, girdle_y), (cx + r * 0.34, tip_y - r * 0.42)], fill=DARK, width=3)


def background():
    img = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(img)
    # 40x25 teletext grid: faint intersection dots.
    for col in range(41):
        for row in range(26):
            x, y = col * W / 40, row * H / 25
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=DARK)
    # Double-rule wireframe border + checkerboard strips.
    d.rectangle([24, 24, W - 25, H - 25], outline=WHITE, width=5)
    d.rectangle([42, 42, W - 43, H - 43], outline=GREY, width=2)
    checker_strip(d, 60, W - 60, 60)
    checker_strip(d, 60, W - 60, H - 78)
    # Corner registration blocks.
    for x, y in [(60, 96), (W - 78, 96), (60, H - 114), (W - 78, H - 114)]:
        d.rectangle([x, y, x + 18, y + 18], outline=WHITE, width=3)

    gem(d, W // 2, 320, 150)
    centred(d, W // 2, 500, "CLASSIC MODERN MINT", font(TITLE_FONTS, 84), WHITE)
    centred(d, W // 2, 612, "GRIDCORE LOADER  ·  CmMint v1.1 WIREFRAME",
            font(MONO_FONTS, 30), GREY)
    # Progress row label; gridcore.script draws 24 blocks centred at
    # 70% height, percent text under them, status message at 86%.
    centred(d, W // 2, int(H * 0.63), "L O A D I N G", font(MONO_FONTS, 28), WHITE)
    mono = font(MONO_FONTS, 26)
    d.text((72, H - 150), "ESC  verbose boot", font=mono, fill=GREY)
    right = "40 x 25"
    box = d.textbbox((0, 0), right, font=mono)
    d.text((W - 72 - (box[2] - box[0]), H - 150), right, font=mono, fill=GREY)
    return img


def block(on):
    img = Image.new("RGB", (44, 52), BLACK)
    d = ImageDraw.Draw(img)
    if on:
        d.rectangle([2, 2, 41, 49], fill=WHITE)
    else:
        d.rectangle([2, 2, 41, 49], outline=GREY, width=3)
    return img


def preview(bg, path, filled=15, total=24):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    bw, gap, bh = 44, 10, 52
    x0 = (W - (total * bw + (total - 1) * gap)) // 2
    y = int(H * 0.70) - bh // 2
    for i in range(total):
        x = x0 + i * (bw + gap)
        if i < filled:
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=WHITE)
        else:
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], outline=GREY, width=3)
    centred(d, W // 2, int(H * 0.755), "62%", font(MONO_FONTS, 28), GREY)
    img.save(path)
    print("preview:", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="also write a preview PNG with the bar part-filled")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    bg = background()
    bg.save(os.path.join(OUT, "background.png"))
    block(True).save(os.path.join(OUT, "block-on.png"))
    block(False).save(os.path.join(OUT, "block-off.png"))
    print("gridcore curtain assets ->", os.path.normpath(OUT))
    if args.preview:
        preview(bg, args.preview)


if __name__ == "__main__":
    main()
