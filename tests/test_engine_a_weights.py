from unittest.mock import patch

from hypecut.scoring.engine_a import EngineA


def test_default_weights_match_current_behavior():
    engine = EngineA()
    assert engine._weights == {"sharpness": 0.3, "motion": 0.4, "face": 0.3}


def test_custom_weights_are_stored_and_used():
    engine = EngineA(weights={"sharpness": 0.1, "motion": 0.1, "face": 0.8})
    assert engine._weights == {"sharpness": 0.1, "motion": 0.1, "face": 0.8}

    with patch("hypecut.scoring.engine_a.read_sample_frames", return_value=[object()]), \
         patch("hypecut.scoring.engine_a.sharpness_score", return_value=0.0), \
         patch("hypecut.scoring.engine_a._average_motion", return_value=0.0), \
         patch("hypecut.scoring.engine_a.face_presence_score_haar", return_value=1.0):
        result = engine.score_segment("fake.mp4", 0.0, 1.0)

    # Only the "face" term contributes (sharpness/motion are 0), weighted at 0.8.
    assert result["combined"] == 80.0
