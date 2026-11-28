"""
Draws the app icons (green tile with a white sprout) into frontend/public/icons.
Run once from the backend folder:   python ..\\deploy\\make_icons.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "frontend" / "public" / "icons"
GREEN, LIGHT, WHITE = (31, 90, 35), (47, 125, 50), (255, 255, 255)


def leaf(d, base, length, width, angle_deg):
    """A pointed leaf starting at `base`, pointing at `angle_deg` (0 = right, 90 = up)."""
    a = math.radians(angle_deg)
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((t * length, width * math.sin(math.pi * t) ** 0.9))
    for i in range(40, -1, -1):
        t = i / 40
        pts.append((t * length, -width * math.sin(math.pi * t) ** 0.9))
    bx, by = base
    d.polygon([(bx + x * math.cos(a) + y * math.sin(a), by - x * math.sin(a) + y * math.cos(a)) for x, y in pts],
              fill=WHITE)


def sprout(d, s, scale):
    """Stem, two leaves and a little soil, centred on a canvas of size s; scale keeps it in the safe zone."""
    c, k = s / 2, s * scale
    top = (c, c - 0.08 * k)
    d.rounded_rectangle([c - 0.032 * k, top[1], c + 0.032 * k, c + 0.30 * k], radius=0.03 * k, fill=WHITE)
    leaf(d, (c - 0.01 * k, top[1] + 0.06 * k), 0.40 * k, 0.12 * k, 150)     # left leaf
    leaf(d, (c + 0.01 * k, top[1] + 0.00 * k), 0.44 * k, 0.13 * k, 35)      # right leaf
    d.ellipse([c - 0.26 * k, c + 0.26 * k, c + 0.26 * k, c + 0.36 * k], fill=LIGHT)


def icon(size, maskable=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskable:
        d.rectangle([0, 0, size, size], fill=GREEN)        # full bleed; Android crops it to a shape
        sprout(d, size, 0.62)
    else:
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size * 0.22, fill=GREEN)
        sprout(d, size, 0.8)
    return img


OUT.mkdir(parents=True, exist_ok=True)
icon(192).save(OUT / "icon-192.png")
icon(512).save(OUT / "icon-512.png")
icon(512, maskable=True).save(OUT / "maskable-512.png")
print("Icons written to", OUT)