"""
Soft colour background for the frosted glass brief: blurred colour fields with a faint dot grid.
Kept light so the pages still print cleanly. Output: images/pbi_background_p1-3.png for Power BI
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"background": (2400, 1350), "pbi_background": (2400, 1500)}  # brief pages, Power BI pages (1600 x 1000)
BASE = (243, 241, 250)
# (centre x, centre y, radius, colour) as fractions of the page; each page gets its own arrangement
LAYOUTS = {
    "p1": [(0.08, 0.10, 0.42, (150, 133, 238)), (0.92, 0.88, 0.40, (246, 160, 132)), (0.78, 0.12, 0.30, (152, 214, 200)),
           (0.40, 0.95, 0.30, (190, 176, 245))],
    "p2": [(0.95, 0.08, 0.42, (150, 133, 238)), (0.05, 0.92, 0.38, (246, 160, 132)), (0.30, 0.10, 0.28, (152, 214, 200)),
           (0.65, 0.92, 0.30, (190, 176, 245))],
    "p3": [(0.10, 0.85, 0.42, (150, 133, 238)), (0.90, 0.15, 0.36, (246, 160, 132)), (0.55, 0.05, 0.26, (152, 214, 200))],
}
for (prefix, (W, H)), (name, blobs) in ((p, l) for p in SIZES.items() for l in LAYOUTS.items()):
    img = Image.new("RGB", (W, H), BASE)
    layer = Image.new("RGB", (W, H), BASE)
    d = ImageDraw.Draw(layer)
    for cx, cy, r, col in blobs:
        R = r * W
        d.ellipse([cx * W - R, cy * H - R, cx * W + R, cy * H + R], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(260))
    img = Image.blend(img, layer, 0.62)
    dots = ImageDraw.Draw(img)
    for x in range(30, W, 36):
        for y in range(30, H, 36):
            dots.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=(255, 255, 255))
    img.save(ROOT / "images" / f"{prefix}_{name}.png", optimize=True)
print("backgrounds written")
