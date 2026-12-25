#!/usr/bin/env python3
"""Draw the catalog icon as a 64 px PNG: a globe outline over the five
WorldRiskIndex classes. No producer logo. stac-js rejects SVG icons, hence PNG.

    python3 tools/icon.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wri  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "catalog" / "_assets" / "icon.png"
S = 256  # drawn at 4x, saved at 64 px
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
bands = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(bands)
cols = wri.PALETTES["risk"]  # very low to very high, as in the default style
h = S / len(cols)
for i, c in enumerate(cols):
    d.rectangle([0, i * h, S, (i + 1) * h], fill=c)
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=48, fill=255)
img.paste(bands, (0, 0), mask)
d = ImageDraw.Draw(img)
c, r, w = S // 2, 84, 10
ink = "#2b2b2b"
d.ellipse([c - r, c - r, c + r, c + r], outline=ink, width=w)
d.ellipse([c - r // 2, c - r, c + r // 2, c + r], outline=ink, width=w - 2)
d.line([c - r, c, c + r, c], fill=ink, width=w - 2)
d.line([c, c - r, c, c + r], fill=ink, width=w - 2)
OUT.parent.mkdir(parents=True, exist_ok=True)
img.resize((64, 64), Image.LANCZOS).save(OUT)
print(OUT)
