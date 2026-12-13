from hypecut.scoring.base import SourceClip, ScoredSegment
from hypecut.selector import score_to_band, generate_options


def _segment(file_path, score, start=0.0, end=0.5, is_drone=False, name=None):
    clip = SourceClip(media_pool_item=None, file_path=file_path, name=name or file_path)
    return ScoredSegment(source_clip=clip, start_sec=start, end_sec=end, score=score, is_drone=is_drone)


def test_score_to_band_boundaries():
    assert score_to_band(100) == "azul"
    assert score_to_band(90) == "azul"
    assert score_to_band(89) == "amarelo"
    assert score_to_band(80) == "amarelo"
    assert score_to_band(79) == "branco"
    assert score_to_band(70) == "branco"
    assert score_to_band(69) == "vermelho"
    assert score_to_band(0) == "vermelho"


def test_generate_options_returns_three_labeled_options():
    segments = [_segment(f"clip{i}.mp4", score=90 - i, start=0.0, end=0.8) for i in range(10)]

    options = generate_options(segments, target_duration_range=(2.0, 4.0))

    assert len(options) == 3
    assert [o.label for o in options] == [
        "Opção 1 — Equilibrado",
        "Opção 2 — Ação",
        "Opção 3 — Close/Rosto",
    ]
    for option in options:
        assert option.color_band in {"azul", "amarelo", "branco", "vermelho"}


def test_generate_options_never_repeats_the_same_clip_back_to_back():
    segments = [
        _segment("clipA.mp4", score=95, start=0.0, end=0.8),
        _segment("clipA.mp4", score=94, start=1.0, end=1.8),
        _segment("clipB.mp4", score=93, start=0.0, end=0.8),
        _segment("clipB.mp4", score=92, start=1.0, end=1.8),
    ]

    options = generate_options(segments, target_duration_range=(1.0, 3.0), num_options=1)
    chosen_paths = [s.source_clip.file_path for s in options[0].segments]

    for i in range(len(chosen_paths) - 1):
        assert chosen_paths[i] != chosen_paths[i + 1]


def test_generate_options_inserts_drone_breather_after_four_picks():
    non_drone = [_segment(f"clip{i}.mp4", score=99 - i, start=0.0, end=0.8) for i in range(8)]
    drone = _segment("DJI_0001.MP4", score=50, start=0.0, end=0.8, is_drone=True, name="DJI_0001.MP4")

    options = generate_options(non_drone + [drone], target_duration_range=(8.0, 10.0), num_options=1)
    segments = options[0].segments

    assert any(s.is_drone for s in segments)


def test_generate_options_respects_max_target_duration():
    segments = [_segment(f"clip{i}.mp4", score=99 - i, start=0.0, end=1.0) for i in range(50)]

    options = generate_options(segments, target_duration_range=(1.0, 5.0), num_options=1)
    total_duration = sum(s.end_sec - s.start_sec for s in options[0].segments)

    assert total_duration <= 5.0 + 1.0
