#!/usr/bin/env python3
"""Generate CmMint Flat Modern wallpaper (+ optional desktop preview).

Wallpaper: soft Bootstrap-primary -> info -> success gradient with
blurred colour fields, a faint GridCore grid, and a Bootstrap
colour-block strip. Deterministic, Pillow only, no Apple artwork.
  python3 scripts/generate-flatmodern-assets.py [--preview PATH]
"""
import argparse
import pathlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
WALL = ROOT / "src/wallpaper/cmmint-flatmodern-1920x1080.png"
W, H = 1920, 1080
PRIMARY, INFO, SUCCESS = (13, 110, 253), (13, 202, 240), (25, 135, 84)
WARNING, DANGER, DARK = (255, 193, 7), (220, 53, 69), (33, 37, 41)
BLOCKS = [PRIMARY, INFO, SUCCESS, WARNING, DANGER]


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def wallpaper() -> Image.Image:
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):  # diagonal primary -> info -> success
        for x in range(0, W, 4):
            t = (x / W * 0.65) + (y / H * 0.35)
            c = lerp(PRIMARY, INFO, t * 2) if t < 0.5 else lerp(INFO, SUCCESS, (t - 0.5) * 2)
            for dx in range(4):
                px[x + dx, y] = c
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-350, -420, 850, 780], fill=(70, 60, 160))     # violet field
    gd.ellipse([1250, 480, 2350, 1580], fill=(0, 90, 70))      # teal field
    gd.ellipse([1050, -500, 2050, 500], fill=(0, 60, 140))     # blue field
    img = Image.blend(img, Image.blend(img, glow, 0.55).filter(ImageFilter.GaussianBlur(180)), 0.8)
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W + 1, 96):  # faint GridCore grid
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 26), width=1)
    for y in range(0, H + 1, 96):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 26), width=1)
    bw = 72  # Bootstrap colour-block strip, bottom-right
    for i, c in enumerate(BLOCKS):
        x = W - 96 - (len(BLOCKS) - i) * bw
        d.rounded_rectangle([x, H - 168, x + bw - 10, H - 106], 14, fill=c + (235,))
    return img


def font(size, bold=False):
    names = (["DejaVuSans-Bold.ttf"] if bold else ["DejaVuSans.ttf"])
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
        for n in names:
            p = pathlib.Path(base + n)
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def preview(path: pathlib.Path) -> None:
    """Mock Flat Modern desktop at 10-foot scale (not a screenshot)."""
    img = wallpaper().convert("RGBA")
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([314, 172, 1434, 872], 22, fill=(0, 0, 0, 80))
    sd.rounded_rectangle([1510, 166, 1850, 566], 20, fill=(0, 0, 0, 70))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img, "RGBA")
    ink, muted, fog, mist, line = (29, 29, 31), (110, 110, 115), (245, 245, 247), (232, 232, 237), (209, 209, 214)
    # window
    wx, wy, ww, wh = 300, 150, 1120, 700
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], 22, fill=(255, 255, 255, 255), outline=line, width=2)
    d.rounded_rectangle([wx, wy, wx + ww, wy + 76], 22, fill=fog + (255,))
    d.rectangle([wx, wy + 54, wx + ww, wy + 76], fill=fog + (255,))
    d.line([(wx, wy + 76), (wx + ww, wy + 76)], fill=line, width=2)
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):  # traffic lights
        cx = wx + 52 + i * 56
        d.ellipse([cx - 15, wy + 23, cx + 15, wy + 53], fill=c + (255,))
    d.text((wx + ww // 2, wy + 38), "Files — Flat Modern", font=font(30, True), fill=ink, anchor="mm")
    # sidebar
    d.rounded_rectangle([wx + 24, wy + 104, wx + 330, wy + wh - 28], 16, fill=fog + (255,))
    for i, (label, sel) in enumerate([("Home", True), ("Documents", False), ("Downloads", False),
                                      ("Pictures", False), ("Music", False), ("Vault", False)]):
        y = wy + 128 + i * 76
        if sel:
            d.rounded_rectangle([wx + 44, y, wx + 310, y + 60], 12, fill=PRIMARY + (255,))
        d.rounded_rectangle([wx + 64, y + 14, wx + 96, y + 46], 8, fill=((255, 255, 255) if sel else BLOCKS[i % 5]) + (255,))
        d.text((wx + 116, y + 30), label, font=font(28, sel), fill=(255, 255, 255) if sel else ink, anchor="lm")
    # file grid: squircle tiles
    labels = ["MarkSmith", "FeedMaster", "SnackMachine", "Sonic", "Vault", "Photos", "Music", "Terminal"]
    for i, label in enumerate(labels):
        gx, gy = wx + 400 + (i % 4) * 172, wy + 140 + (i // 4) * 230
        d.rounded_rectangle([gx, gy, gx + 116, gy + 116], 28, fill=(255, 255, 255, 255), outline=line, width=2)
        d.rounded_rectangle([gx + 26, gy + 26, gx + 90, gy + 90], 16, fill=BLOCKS[i % 5] + (255,))
        d.text((gx + 58, gy + 146), label, font=font(24), fill=ink, anchor="mm")
    # buttons row
    for i, (label, bg, fg) in enumerate([("Open", PRIMARY, (255, 255, 255)), ("Cancel", mist, ink)]):
        bx = wx + 400 + i * 240
        d.rounded_rectangle([bx, wy + wh - 116, bx + 210, wy + wh - 48], 16, fill=bg + (255,))
        d.text((bx + 105, wy + wh - 82), label, font=font(28, True), fill=fg, anchor="mm")
    # menu card
    mx, my = 1500, 150
    d.rounded_rectangle([mx, my, mx + 340, my + 400], 20, fill=(255, 255, 255, 248), outline=line, width=2)
    for i, label in enumerate(["New Window", "Open…", "Settings", "About CmMint", "Log Out"]):
        y = my + 24 + i * 74
        if i == 1:
            d.rounded_rectangle([mx + 14, y, mx + 326, y + 60], 12, fill=PRIMARY + (255,))
        d.text((mx + 36, y + 30), label, font=font(28), fill=(255, 255, 255) if i == 1 else ink, anchor="lm")
    # desktop icons right
    for i, label in enumerate(["Home", "Trash"]):
        gx, gy = 1760, 600 + i * 180
        d.rounded_rectangle([gx, gy, gx + 96, gy + 96], 24, fill=(255, 255, 255, 240))
        d.rounded_rectangle([gx + 22, gy + 22, gx + 74, gy + 74], 12, fill=BLOCKS[(i + 2) % 5] + (255,))
        d.text((gx + 48, gy + 122), label, font=font(24, True), fill=(255, 255, 255), anchor="mm")
    # bottom panel (paint only; layout is the panel lane's)
    d.rectangle([0, H - 72, W, H], fill=fog + (238,))
    d.line([(0, H - 72), (W, H - 72)], fill=line, width=2)
    d.rounded_rectangle([22, H - 60, 150, H - 12], 14, fill=PRIMARY + (255,))
    d.text((86, H - 36), "CmMint", font=font(27, True), fill=(255, 255, 255), anchor="mm")
    for i in range(6):
        x = 190 + i * 84
        d.rounded_rectangle([x, H - 58, x + 56, H - 14], 14, fill=(255, 255, 255, 255), outline=line, width=2)
        d.rounded_rectangle([x + 13, H - 45, x + 43, H - 27], 7, fill=BLOCKS[i % 5] + (255,))
    d.text((W - 40, H - 36), "Fri 25 Dec  12:08", font=font(28, True), fill=ink, anchor="rm")
    d.text((60, 64), "CmMint Flat Modern — preview (mock, 10-foot scale)", font=font(34, True),
           fill=(255, 255, 255), anchor="lm")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path)
    print(f"preview -> {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=pathlib.Path, help="also render desktop preview PNG here")
    args = ap.parse_args()
    WALL.parent.mkdir(parents=True, exist_ok=True)
    wallpaper().save(WALL)
    print(f"wallpaper -> {WALL} ({W}x{H})")
    if args.preview:
        preview(args.preview)


if __name__ == "__main__":
    main()
