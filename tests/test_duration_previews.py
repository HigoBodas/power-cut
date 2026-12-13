from PIL import Image

from hypecut.gui.duration_previews import DURATION_PREVIEW_PATHS, ensure_duration_preview_assets


def test_ensure_duration_preview_assets_creates_three_valid_pngs():
    for path in DURATION_PREVIEW_PATHS.values():
        path.unlink(missing_ok=True)

    ensure_duration_preview_assets()

    assert set(DURATION_PREVIEW_PATHS.keys()) == {"short", "medium", "ready"}
    for key, path in DURATION_PREVIEW_PATHS.items():
        assert path.exists(), key
        with Image.open(path) as img:
            assert img.size == (240, 240)


def test_ensure_duration_preview_assets_is_idempotent():
    ensure_duration_preview_assets()
    first_mtime = DURATION_PREVIEW_PATHS["short"].stat().st_mtime
    ensure_duration_preview_assets()
    second_mtime = DURATION_PREVIEW_PATHS["short"].stat().st_mtime
    assert first_mtime == second_mtime
