from hypecut.progress_eta import (
    EtaEstimator,
    clip_weight_seconds,
    fill_missing_weights,
    format_eta,
)


class FakeItem:
    def __init__(self, props):
        self.props = props

    def GetClipProperty(self):
        return self.props


def test_clip_weight_from_frames_and_fps():
    assert clip_weight_seconds(FakeItem({"Frames": "240", "FPS": "24"})) == 10.0


def test_clip_weight_missing_returns_none():
    assert clip_weight_seconds(FakeItem({})) is None
    assert clip_weight_seconds(object()) is None


def test_fill_missing_uses_average_of_known():
    assert fill_missing_weights([10.0, None, 30.0]) == [10.0, 20.0, 30.0]
    assert fill_missing_weights([None, None]) == [1.0, 1.0]


def test_no_estimate_before_minimum_time_or_progress():
    eta = EtaEstimator(total_weight=100)
    assert eta.remaining_seconds(done_weight=50, elapsed=2) is None
    assert eta.remaining_seconds(done_weight=0, elapsed=60) is None


def test_estimate_scales_with_remaining_material():
    eta = EtaEstimator(total_weight=100)
    # 25 s de material em 50 s de relógio -> faltam 75 s de material = 150 s
    assert eta.remaining_seconds(done_weight=25, elapsed=50) == 150
    assert eta.remaining_seconds(done_weight=100, elapsed=50) == 0.0


def test_format_eta():
    assert format_eta(None) == "calculando…"
    assert format_eta(30) == "menos de 1 min"
    assert format_eta(12 * 60 + 10) == "~12 min"
    assert format_eta(65 * 60) == "~1h05"
