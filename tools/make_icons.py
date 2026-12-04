#!/usr/bin/env python3
"""App icons: a coloured square with 1-3 letters (apps.json: theme_color, icon_text).
The build calls this automatically for any program that has no icons yet. Needs Pillow: pip install pillow
To use your own artwork instead, put four PNGs in assets/icons/<id>/ with the same names and sizes."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf"]


def font(size):
    for f in FONTS:
        if pathlib.Path(f).exists():
            return ImageFont.truetype(f, size)
    sys.exit("No bold font found; edit FONTS in tools/make_icons.py")


def icon(size, colour, text, rounded, text_scale):
    scale = 4
    big = size * scale
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if rounded:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 0.22), fill=colour)
    else:
        d.rectangle([0, 0, big, big], fill=colour)
    target = big * text_scale
    fs = int(big * 0.5)
    while True:
        f = font(fs)
        box = d.textbbox((0, 0), text, font=f)
        if box[2] - box[0] <= target and box[3] - box[1] <= target * 0.8:
            break
        fs -= 4
    box = d.textbbox((0, 0), text, font=f)
    x = (big - (box[2] - box[0])) / 2 - box[0]
    y = (big - (box[3] - box[1])) / 2 - box[1]
    d.text((x, y), text, font=f, fill="white")
    return img.resize((size, size), Image.LANCZOS)


def make_set(out, colour, text):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    icon(192, colour, text, True, 0.62).save(out / "icon-192.png")
    icon(512, colour, text, True, 0.62).save(out / "icon-512.png")
    icon(512, colour, text, False, 0.45).save(out / "icon-maskable-512.png")   # fills the square; text in safe zone
    icon(180, colour, text, False, 0.62).convert("RGB").save(out / "apple-touch-icon.png")  # iOS rounds it itself


if __name__ == "__main__":
    # python3 tools/make_icons.py            -> remake every icon from apps.json (replaces custom artwork!)
    config = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))
    site = config["site"]
    make_set(ROOT / "assets" / "icons" / "_site", site["theme_color"], site["icon_text"])
    for app in config["apps"]:
        make_set(ROOT / "assets" / "icons" / app["id"], app["theme_color"], app["icon_text"])
        print("icons:", app["id"])
