import cv2
import numpy as np
import pytest

from hypecut.scoring.base import SourceClip, ScoredSegment, is_drone_clip
from hypecut.scoring.engine_a import EngineA


def test_is_drone_clip_matches_dji_prefix_case_insensitive():
    assert is_drone_clip("DJI_0042.MP4") is True
    assert is_drone_clip("dji_0042.mp4") is True
    assert is_drone_clip("C0857.MP4") is False


def test_scored_segment_holds_expected_fields():
    clip = SourceClip(media_pool_item=None, file_path="clip.mp4", name="clip.mp4")
    segment = ScoredSegment(source_clip=clip, start_sec=1.0, end_sec=1.5, score=80.0, is_drone=False)

    assert segment.source_clip.file_path == "clip.mp4"
    assert segment.end_sec - segment.start_sec == pytest.approx(0.5)


@pytest.fixture
def static_vs_dynamic_video(tmp_path):
    path = str(tmp_path / "static_dynamic.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, 30.0, (80, 80))

    static_frame = np.full((80, 80, 3), 120, dtype=np.uint8)
    for _ in range(30):
        writer.write(static_frame)

    rng = np.random.default_rng(seed=7)
    for _ in range(30):
        writer.write(rng.integers(0, 255, size=(80, 80, 3), dtype=np.uint8))

    writer.release()
    return path


def test_engine_a_scores_dynamic_segment_higher_than_static(static_vs_dynamic_video):
    engine = EngineA()

    static_result = engine.score_segment(static_vs_dynamic_video, start_sec=0.0, end_sec=1.0)
    dynamic_result = engine.score_segment(static_vs_dynamic_video, start_sec=1.0, end_sec=2.0)

    static_score = static_result["combined"]
    dynamic_score = dynamic_result["combined"]
    assert 0.0 <= static_score <= 100.0
    assert 0.0 <= dynamic_score <= 100.0
    assert dynamic_score > static_score
