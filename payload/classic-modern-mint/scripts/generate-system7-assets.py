#!/usr/bin/env python3
"""Generate CmMint Classic Modern v1.0 mono-pattern wallpaper, pattern
set + preview mockup.

Deterministic, PIL-only. Retro Mac dither pattern + Bootstrap colour
blocks/grid. No Apple artwork: the smiling computer is generic line art.
Usage:
  generate-system7-assets.py [--wallpaper PATH] [--tile PATH] [--preview PATH]
Defaults write into ../src/wallpaper/ relative to this script.
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow required: sudo apt install -y python3-pil")

INK = (0, 0, 0)
PAPER = (255, 255, 255)
PLATINUM = (221, 221, 221)
PLAT_DARK = (187, 187, 187)
BOOTSTRAP = [
    (13, 110, 253), (108, 117, 125), (25, 135, 84), (13, 202, 240),
    (255, 193, 7), (220, 53, 69), (248, 249, 250), (33, 37, 41),
]
FONT_CANDIDATES = {
    "chicago": ["~/.local/share/fonts/ChicagoFLF.ttf",
                "~/.local/share/fonts/1ChicagoFLF.ttf"],
    "pressstart": ["~/Code/Depot/fonts/press-start-2p/PressStart2P-Regular.ttf"],
    "inter": ["/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "inter_reg": ["/usr/share/fonts/opentype/inter/Inter-Regular.otf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
}


def font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        path = os.path.expanduser(path)
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def mono_pattern(w, h, cell=6):
    """Refined v1.0 checkerboard: larger 6px cells, softer mono contrast
    (calm behind the centre hero + white-plaque Chicago labels, no
    moire at 10-foot). Reference: system7.style pattern, design only."""
    img = Image.new("RGB", (w, h), (168, 168, 168))
    d = ImageDraw.Draw(img)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            tone = (188, 188, 188) if (x // cell + y // cell) % 2 == 0 else (148, 148, 148)
            d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=tone)
    return img

# Clearly winking cool pixel Mac face: left eye open, right eye a
# thick closed wink arc + raised brow + smirk. Original bitmap.
# '#' ink, 'R' Bootstrap red cheek/tongue, 'C' cyan cheek, '.' paper.
PIXEL_MAC = [
    "....################....",
    "..##................##..",
    ".#....................#.",
    "#...################...#",
    "#..#................#..#",
    "#..#................#..#",
    "#..#...###.....#...##..#",
    "#..#..#...#.....###.#..#",
    "#..#..#.#.#.........#..#",
    "#..#..#...#....##...#..#",
    "#..#...###..........#..#",
    "#..#.R......######.C#..#",
    "#..#.......#.....#..#..#",
    "#..#........#####...#..#",
    "#...################...#",
    "#......................#",
    "#......##########......#",
    ".#....................#.",
    "..####################..",
    "......############......",
]

def pixel_mac(d, cx, cy, px=16):
    rows, cols = len(PIXEL_MAC), len(PIXEL_MAC[0])
    x0, y0 = cx - cols * px // 2, cy - rows * px // 2
    colours = {"#": INK, "R": BOOTSTRAP[5], "C": BOOTSTRAP[3]}
    d.rectangle([x0 - px, y0 - px, x0 + cols * px + px, y0 + rows * px + px],
                fill=PAPER)
    for y, row in enumerate(PIXEL_MAC):
        for x, ch in enumerate(row):
            if ch in colours:
                d.rectangle([x0 + x * px, y0 + y * px,
                             x0 + x * px + px - 1, y0 + y * px + px - 1],
                            fill=colours[ch])
    return (x0, y0, x0 + cols * px, y0 + rows * px)

# Classic 8x8 desktop patterns (original bitmaps in the System 7
# idiom; no Apple pattern data copied). 1 = ink, 0 = paper.
PATTERNS = {
    "gray-50": ["10101010", "01010101"] * 4,
    "dots": ["10001000", "00000000", "00100010", "00000000",
             "10001000", "00000000", "00100010", "00000000"],
    "diagonal": ["10000001", "01000010", "00100100", "00011000",
                 "00011000", "00100100", "01000010", "10000001"],
    "weave": ["11001100", "11001100", "00110011", "00110011"] * 2,
    "bricks": ["11111111", "10001000", "11111111", "00100010"] * 2,
    "pinstripe": ["11111111", "00000000", "11111111", "00000000"] * 2,
}

def pattern_tile(name, size=64, cell=4):
    rows = PATTERNS[name]
    img = Image.new("RGB", (size, size), PAPER)
    d = ImageDraw.Draw(img)
    for ty in range(0, size, 8 * cell):
        for tx in range(0, size, 8 * cell):
            for y, row in enumerate(rows):
                for x, bit in enumerate(row):
                    if bit == "1":
                        d.rectangle([tx + x * cell, ty + y * cell,
                                     tx + x * cell + cell - 1,
                                     ty + y * cell + cell - 1], fill=INK)
    return img

def pattern_set(directory):
    os.makedirs(directory, exist_ok=True)
    out = []
    for name in PATTERNS:
        path = os.path.join(directory, f"pattern-{name}.png")
        pattern_tile(name).save(path)
        out.append(path)
    return out


def pinstripes(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=PAPER)
    y = y0 + 3
    while y < y1:
        d.line([x0, y, x1, y], fill=PLAT_DARK, width=2)
        y += 5
    d.line([x0, y1, x1, y1], fill=INK, width=3)


def window(d, box, title, title_size=30):
    x0, y0, x1, y1 = box
    d.rectangle([x0 + 10, y0 + 10, x1 + 10, y1 + 10], fill=(60, 60, 60))
    d.rectangle(box, fill=PAPER, outline=INK, width=3)
    pinstripes(d, (x0, y0, x1, y0 + 52))
    # close box left, zoom right (System 7)
    d.rectangle([x0 + 14, y0 + 10, x0 + 46, y0 + 42], fill=PLATINUM, outline=INK, width=3)
    d.rectangle([x1 - 46, y0 + 10, x1 - 14, y0 + 42], fill=PLATINUM, outline=INK, width=3)
    d.rectangle([x1 - 38, y0 + 18, x1 - 22, y0 + 34], outline=INK, width=3)
    f = font("chicago", title_size)
    tw = d.textlength(title, font=f)
    cx = (x0 + x1) // 2
    d.rectangle([cx - tw // 2 - 14, y0 + 6, cx + tw // 2 + 14, y0 + 46], fill=PAPER)
    d.text((cx - tw / 2, y0 + 10), title, font=f, fill=INK)


def smiling_computer(d, cx, cy, s=1.0):
    w, h = int(150 * s), int(120 * s)
    d.rounded_rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2],
                        radius=int(14 * s), fill=PAPER, outline=INK, width=max(3, int(4 * s)))
    d.rectangle([cx - w // 2 + 14, cy - h // 2 + 14, cx + w // 2 - 14, cy + h // 2 - 34],
                outline=INK, width=3)
    for ex in (-32, 32):
        d.ellipse([cx + ex * s - 7, cy - 26 * s, cx + ex * s + 7, cy - 10 * s], fill=INK)
    d.arc([cx - 34 * s, cy - 16 * s, cx + 34 * s, cy + 26 * s], 15, 165, fill=INK, width=max(3, int(4 * s)))
    d.line([cx - w // 2 + 18, cy + h // 2 - 16, cx + w // 2 - 18, cy + h // 2 - 16], fill=INK, width=3)


def colour_grid(d, x, y, cols=8, cell=44, gap=6):
    for i, c in enumerate(BOOTSTRAP * 2):
        cx = x + (i % cols) * (cell + gap)
        cy = y + (i // cols) * (cell + gap)
        d.rectangle([cx, cy, cx + cell, cy + cell], fill=c, outline=INK, width=3)


def wallpaper(path, w=1920, h=1080):
    """Centre hero: ClassicModern(TM) wordmark + winking cool pixel Mac
    on a white plaque over the refined mono checkerboard."""
    img = mono_pattern(w, h, cell=6)
    d = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2 - 30
    plaque = (cx - 470, cy - 330, cx + 470, cy + 330)
    d.rectangle([plaque[0] + 14, plaque[1] + 14, plaque[2] + 14, plaque[3] + 14],
                fill=INK)
    d.rectangle(plaque, fill=PAPER, outline=INK, width=4)
    # pinstripe header inside plaque
    for y in range(plaque[1] + 10, plaque[1] + 54, 8):
        d.line([plaque[0] + 4, y, plaque[2] - 4, y], fill=PLAT_DARK, width=3)
    d.line([plaque[0], plaque[1] + 58, plaque[2], plaque[1] + 58], fill=INK, width=3)
    pixel_mac(d, cx, cy - 105, px=15)
    word = "ClassicModern\u2122"
    f = font("chicago", 84)
    tw = d.textlength(word, font=f)
    d.text((cx - tw / 2, cy + 92), word, font=f, fill=INK)
    sub = "CLASSIC MODERN MINT  v1.0"
    f2 = font("pressstart", 22)
    tw2 = d.textlength(sub, font=f2)
    d.text((cx - tw2 / 2, cy + 196), sub, font=f2, fill=INK)
    # Bootstrap colour blocks row
    bw, gap = 64, 10
    x = cx - (8 * bw + 7 * gap) // 2
    for i, c in enumerate(BOOTSTRAP):
        d.rectangle([x + i * (bw + gap), cy + 248,
                     x + i * (bw + gap) + bw, cy + 248 + 44],
                    fill=c, outline=INK, width=3)
    img.save(path)
    return img.size


def tile(path):
    mono_pattern(64, 64, cell=6).save(path)


def preview(path, w=1600, h=1000):
    img = mono_pattern(w, h, cell=4)
    d = ImageDraw.Draw(img)
    # menu bar (mockup only; panel layout belongs to the panel lane)
    d.rectangle([0, 0, w, 56], fill=PLATINUM, outline=INK, width=3)
    d.text((28, 12), "CmMint   File   Edit   View   Special",
           font=font("chicago", 30), fill=INK)
    d.text((w - 250, 12), "Fri 12:00", font=font("chicago", 30), fill=INK)
    # main window
    window(d, (120, 130, 1080, 820), "Classic Modern Mint")
    d.text((170, 230), "System 7 desktop,", font=font("chicago", 52), fill=INK)
    d.text((170, 295), "Bootstrap colour.", font=font("chicago", 52), fill=BOOTSTRAP[0])
    d.text((170, 380), "Mono pattern  ·  pinstripe windows  ·  10-foot type",
           font=font("inter_reg", 30), fill=(33, 37, 41))
    colour_grid(d, 170, 450, cols=8, cell=72, gap=10)
    # big Pico/USX buttons
    for i, (label, bg, fg) in enumerate([
            ("Try CmMint", BOOTSTRAP[0], PAPER), ("Install", PLATINUM, INK)]):
        bx = 170 + i * 330
        d.rounded_rectangle([bx + 6, 706, bx + 306, 782], radius=14, fill=(90, 90, 90))
        d.rounded_rectangle([bx, 700, bx + 300, 776], radius=14, fill=bg, outline=INK, width=3)
        f = font("inter", 34)
        tw = d.textlength(label, font=f)
        d.text((bx + (300 - tw) / 2, 718), label, font=f, fill=fg)
    # dropdown menu
    d.rectangle([1166, 206, 1506, 546], fill=(60, 60, 60))
    d.rectangle([1156, 196, 1496, 536], fill=PAPER, outline=INK, width=3)
    items = ["About CmMint", "Files", "Terminal", "Software", "Settings"]
    for i, label in enumerate(items):
        y = 212 + i * 64
        if i == 1:
            d.rectangle([1164, y - 6, 1488, y + 48], fill=BOOTSTRAP[0])
        d.text((1196, y), label, font=font("inter_reg", 32),
               fill=PAPER if i == 1 else INK)
    # desktop icons right
    for i, label in enumerate(["Vault", "Shared", "Trash"]):
        y = 610 + i * 130
        d.rectangle([1330, y, 1422, y + 72], fill=PAPER, outline=INK, width=3)
        d.rectangle([1330, y, 1422, y + 18], fill=BOOTSTRAP[i * 2 + 2], outline=INK, width=3)
        f = font("chicago", 28)
        tw = d.textlength(label, font=f)
        d.rectangle([1376 - tw / 2 - 8, y + 80, 1376 + tw / 2 + 8, y + 116], fill=PAPER)
        d.text((1376 - tw / 2, y + 84), label, font=f, fill=INK)
    img.save(path)
    return img.size


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    default_wp = os.path.join(here, "..", "src", "wallpaper",
                              "cmmint-system7-mono-1920x1080.png")
    ap = argparse.ArgumentParser()
    ap.add_argument("--wallpaper", default=os.path.normpath(default_wp))
    ap.add_argument("--tile", default=None)
    ap.add_argument("--preview", default=None)
    ap.add_argument("--patterns", default=None,
                    help="directory for the 8x8 mono pattern set")
    args = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(args.wallpaper)), exist_ok=True)
    print("wallpaper", args.wallpaper, wallpaper(args.wallpaper))
    if args.tile:
        tile(args.tile)
        print("tile", args.tile, (64, 64))
    if args.preview:
        print("preview", args.preview, preview(args.preview))
    if args.patterns:
        for path in pattern_set(args.patterns):
            print("pattern", path)


if __name__ == "__main__":
    main()
