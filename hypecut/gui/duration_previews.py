from pathlib import Path

from PIL import Image, ImageDraw

_ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "duration_previews"

DURATION_PREVIEW_PATHS: dict[str, Path] = {
    "short": _ASSETS_DIR / "short.png",
    "medium": _ASSETS_DIR / "medium.png",
    "ready": _ASSETS_DIR / "ready.png",
}

_BG = (20, 20, 20, 255)
_BLUE = (6, 67, 177, 255)
_BLUE_LIGHT = (94, 198, 255, 255)
_WHITE = (245, 245, 245, 255)
_GREEN = (46, 125, 50, 255)


def _draw_short(draw: ImageDraw.ImageDraw) -> None:
    # Fast-cut / "dopaminergic" style: a burst of short, uneven vertical bars.
    bar_x = 30
    heights = [70, 130, 90, 160, 60, 140, 100]
    for i, h in enumerate(heights):
        x0 = bar_x + i * 26
        y1 = 190
        y0 = y1 - h
        color = _BLUE_LIGHT if i % 2 == 0 else _BLUE
        draw.rectangle([x0, y0, x0 + 16, y1], fill=color)


def _draw_medium(draw: ImageDraw.ImageDraw) -> None:
    # "Concept" style: one clean centered frame, like a single held shot.
    draw.rectangle([48, 48, 192, 192], outline=_BLUE_LIGHT, width=6)
    draw.rectangle([78, 78, 162, 162], fill=_BLUE)


def _draw_ready(draw: ImageDraw.ImageDraw) -> None:
    # "Ready to post" style: a checkmark badge.
    draw.ellipse([40, 40, 200, 200], fill=_GREEN)
    draw.line([(85, 122), (112, 152)], fill=_WHITE, width=14, joint="curve")
    draw.line([(112, 152), (168, 90)], fill=_WHITE, width=14, joint="curve")


_DRAWERS = {"short": _draw_short, "medium": _draw_medium, "ready": _draw_ready}


def ensure_duration_preview_assets() -> None:
    _ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for key, path in DURATION_PREVIEW_PATHS.items():
        if path.exists():
            continue
        image = Image.new("RGBA", (240, 240), _BG)
        draw = ImageDraw.Draw(image)
        _DRAWERS[key](draw)
        image.save(path)
