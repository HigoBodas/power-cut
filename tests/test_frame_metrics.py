import numpy as np

from hypecut.scoring.frame_metrics import (
    sharpness_score,
    motion_score,
    load_haar_cascade,
    face_presence_score_haar,
    sample_frame_indices,
)


def test_sharpness_score_ranks_noisy_frame_above_flat_frame():
    flat_frame = np.full((100, 100, 3), 128, dtype=np.uint8)
    rng = np.random.default_rng(seed=1)
    noisy_frame = rng.integers(0, 255, size=(100, 100, 3), dtype=np.uint8)

    assert sharpness_score(noisy_frame) > sharpness_score(flat_frame)


def test_motion_score_is_zero_for_identical_frames():
    frame = np.full((50, 50, 3), 100, dtype=np.uint8)
    assert motion_score(frame, frame) == 0.0


def test_motion_score_is_positive_for_different_frames():
    frame_a = np.zeros((50, 50, 3), dtype=np.uint8)
    frame_b = np.full((50, 50, 3), 255, dtype=np.uint8)
    assert motion_score(frame_a, frame_b) > 0.0


def test_face_presence_score_is_zero_on_blank_frame():
    cascade = load_haar_cascade()
    blank_frame = np.full((200, 200, 3), 200, dtype=np.uint8)
    assert face_presence_score_haar(blank_frame, cascade) == 0.0


def test_sample_frame_indices_stays_within_range_and_returns_requested_count():
    indices = sample_frame_indices(start_frame=0, end_frame=100, count=5)
    assert len(indices) == 5
    assert all(0 <= i < 100 for i in indices)
    assert indices == sorted(indices)
