import cv2
import numpy as np
import pytest

from hypecut.scene_detector import detect_scenes


@pytest.fixture
def two_shot_video(tmp_path):
    path = str(tmp_path / "two_shots.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, 30.0, (64, 64))

    dark_frame = np.full((64, 64, 3), 10, dtype=np.uint8)
    for _ in range(30):
        writer.write(dark_frame)

    bright_frame = np.full((64, 64, 3), 240, dtype=np.uint8)
    for _ in range(30):
        writer.write(bright_frame)

    writer.release()
    return path


def test_detect_scenes_finds_the_hard_cut(two_shot_video):
    scenes = detect_scenes(two_shot_video)

    assert len(scenes) == 2
    first_start, first_end = scenes[0]
    assert first_start == pytest.approx(0.0, abs=0.05)
    assert first_end == pytest.approx(1.0, abs=0.2)
