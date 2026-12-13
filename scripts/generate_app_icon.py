#!/usr/bin/env python3
"""Generate HypeCut's macOS app icon (.icns) from the brand mark geometry.

One-off build script, not part of the shipped package: run manually
whenever the mark's geometry or colors change, then commit the .icns.
"""
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

BLUE = (6, 67, 177, 255)
BLUE_LIGHT = (94, 198, 255, 255)
GRAPHITE = (20, 20, 20, 255)

WHITE = (255, 255, 255, 255)

ROOT = Path(__file__).resolve().parent.parent
ICONSET_DIR = ROOT / "AppIcon.iconset"
OUTPUT_ICNS = ROOT / "HypeCut.app" / "Contents" / "Resources" / "AppIcon.icns"
OUTPUT_BADGE = ROOT / "hypecut" / "gui" / "assets" / "icon_circle.png"

# Geometry below mirrors the 0-240 viewBox used in the brand system artboard.
SCALE = 1000 / 240.0


def sparkle_points(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
    """A sharp 4-point sparkle/diamond-star: tips at N/E/S/W, pinched waist between."""
    inner = r * 0.16
    pts = []
    for i in range(4):
        tip_angle = i * math.pi / 2 - math.pi / 2  # start pointing up
        waist_angle = tip_angle + math.pi / 4
        tx, ty = cx + r * math.cos(tip_angle), cy + r * math.sin(tip_angle)
        wx, wy = cx + inner * math.cos(waist_angle), cy + inner * math.sin(waist_angle)
        pts.append((tx, ty))
        pts.append((wx, wy))
    return pts


def draw_mark(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    s = size / 240.0  # local scale within the 240x240 glyph space, padded into `size`

    # padding so the glyph doesn't touch the edges (macOS icon convention)
    pad = size * 0.12
    scale = (size - 2 * pad) / 240.0

    def pt(x, y):
        return (pad + x * scale, pad + y * scale)

    # rounded background square (macOS applies its own corner mask, but a filled
    # rounded rect reads correctly for Dock/Finder previews too)
    draw.rounded_rectangle([0, 0, size, size], radius=size * 0.22, fill=GRAPHITE)

    # quarter-circle "frame corner" (pie slice), top-left
    bbox_r = 84 * scale
    cx, cy = pt(24, 24)
    draw.pieslice([cx - bbox_r, cy - bbox_r, cx + bbox_r, cy + bbox_r], start=0, end=90, fill=BLUE)

    # big sparkle, top-right
    bx, by = pt(150, 66)
    draw.polygon(sparkle_points(bx, by, 34 * scale), fill=BLUE_LIGHT)

    # small sparkle, center
    sx, sy = pt(108, 112)
    draw.polygon(sparkle_points(sx, sy, 15 * scale), fill=BLUE_LIGHT)

    # circle, bottom-left
    circ_r = 30 * scale
    ccx, ccy = pt(55, 165)
    draw.ellipse([ccx - circ_r, ccy - circ_r, ccx + circ_r, ccy + circ_r], fill=BLUE)

    # "D" play-arrow shape, bottom-right: flat left edge, semicircular right bulge
    dx0, dy0 = pt(100, 135)
    dx1, dy1 = pt(180, 195)
    r = (dy1 - dy0) / 2
    draw.rectangle([dx0, dy0, dx1 - r, dy1], fill=BLUE_LIGHT)
    draw.pieslice([dx1 - 2 * r, dy0, dx1, dy1], start=-90, end=90, fill=BLUE_LIGHT)

    return img


def draw_circle_badge(size: int) -> Image.Image:
    """Graphite circular badge with the colored mark centered — used in the GUI
    header and as the window/dialog icon, not the Dock tile (which stays the
    square .icns)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = size * 0.14
    scale = (size - 2 * pad) / 240.0

    def pt(x, y):
        return (pad + x * scale, pad + y * scale)

    draw.ellipse([0, 0, size, size], fill=GRAPHITE)

    bbox_r = 64 * scale
    cx, cy = pt(24, 24)
    draw.pieslice([cx - bbox_r, cy - bbox_r, cx + bbox_r, cy + bbox_r], start=0, end=90, fill=BLUE)

    bx, by = pt(150, 66)
    draw.polygon(sparkle_points(bx, by, 26 * scale), fill=BLUE_LIGHT)

    circ_r = 22 * scale
    ccx, ccy = pt(55, 165)
    draw.ellipse([ccx - circ_r, ccy - circ_r, ccx + circ_r, ccy + circ_r], fill=BLUE)

    dx0, dy0 = pt(100, 135)
    dx1, dy1 = pt(168, 195)
    r = (dy1 - dy0) / 2
    draw.rectangle([dx0, dy0, dx1 - r, dy1], fill=BLUE_LIGHT)
    draw.pieslice([dx1 - 2 * r, dy0, dx1, dy1], start=-90, end=90, fill=BLUE_LIGHT)

    return img


def main():
    ICONSET_DIR.mkdir(exist_ok=True)
    sizes = [16, 32, 64, 128, 256, 512, 1024]
    for sz in sizes:
        img = draw_mark(sz)
        img.save(ICONSET_DIR / f"icon_{sz}x{sz}.png")
        if sz <= 512:
            img2x = draw_mark(sz * 2)
            img2x.save(ICONSET_DIR / f"icon_{sz}x{sz}@2x.png")

    # macOS's iconutil expects a strict naming/size set; build a conforming copy.
    mapping = {
        "icon_16x16.png": 16,
        "icon_16x16@2x.png": 32,
        "icon_32x32.png": 32,
        "icon_32x32@2x.png": 64,
        "icon_128x128.png": 128,
        "icon_128x128@2x.png": 256,
        "icon_256x256.png": 256,
        "icon_256x256@2x.png": 512,
        "icon_512x512.png": 512,
        "icon_512x512@2x.png": 1024,
    }
    for name, sz in mapping.items():
        draw_mark(sz).save(ICONSET_DIR / name)

    OUTPUT_ICNS.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["iconutil", "-c", "icns", str(ICONSET_DIR), "-o", str(OUTPUT_ICNS)],
        check=True,
    )
    print(f"wrote {OUTPUT_ICNS}")

    OUTPUT_BADGE.parent.mkdir(parents=True, exist_ok=True)
    draw_circle_badge(176).save(OUTPUT_BADGE)
    print(f"wrote {OUTPUT_BADGE}")


if __name__ == "__main__":
    main()
