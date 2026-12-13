import numpy as np

from hypecut.scoring.engine_b import EngineB


def test_detect_face_center_returns_none_on_blank_frame():
    engine = EngineB()
    blank_frame = np.full((200, 200, 3), 200, dtype=np.uint8)

    assert engine.detect_face_center(blank_frame) is None


def test_engine_b_name_is_in_portuguese():
    assert EngineB.name == "Motor B — Preciso"
