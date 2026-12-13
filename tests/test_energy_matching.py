from hypecut.beat_detection import BeatInfo
from hypecut.energy_matching import compute_intensity_windows, match_segments_to_windows
from hypecut.scoring.base import SourceClip, ScoredSegment


def _segment(name, motion, sharpness):
    clip = SourceClip(media_pool_item=None, file_path=name, name=name)
    return ScoredSegment(
        source_clip=clip, start_sec=0.0, end_sec=1.0, score=0.0, is_drone=False,
        sharpness_norm=sharpness, motion_norm=motion, face_norm=0.0,
    )


def test_compute_intensity_windows_ranks_denser_beat_regions_higher():
    # Janela 0-2s: 1 batida (calma). Janela 2-4s: 4 batidas (intensa).
    beat_info = BeatInfo(tempo_bpm=120.0, beats=[1.0, 2.2, 2.6, 3.0, 3.4])

    windows = compute_intensity_windows(beat_info, total_duration=4.0, window_sec=2.0)

    assert len(windows) == 2
    calm_window, intense_window = windows
    assert calm_window.start_sec == 0.0
    assert intense_window.start_sec == 2.0
    assert intense_window.target_intensity > calm_window.target_intensity
    assert intense_window.target_intensity == 1.0  # janela mais densa normaliza pra 1.0


def test_match_segments_to_windows_gives_high_energy_clip_to_intense_window():
    calm_segment = _segment("calmo.mp4", motion=0.1, sharpness=0.2)
    energetic_segment = _segment("energia.mp4", motion=0.9, sharpness=0.8)

    beat_info = BeatInfo(tempo_bpm=120.0, beats=[1.0, 2.2, 2.6, 3.0, 3.4])
    windows = compute_intensity_windows(beat_info, total_duration=4.0, window_sec=2.0)

    matched = match_segments_to_windows([calm_segment, energetic_segment], windows)

    assert len(matched) == 2
    assert matched[0].source_clip.file_path == "calmo.mp4"  # janela calma (0-2s), primeira na ordem cronologica
    assert matched[1].source_clip.file_path == "energia.mp4"  # janela intensa (2-4s)


def test_match_segments_to_windows_handles_more_windows_than_segments():
    only_segment = _segment("unico.mp4", motion=0.5, sharpness=0.5)
    beat_info = BeatInfo(tempo_bpm=120.0, beats=[0.5, 2.5, 4.5])

    windows = compute_intensity_windows(beat_info, total_duration=6.0, window_sec=2.0)
    matched = match_segments_to_windows([only_segment], windows)

    assert len(matched) == len(windows)
    assert all(seg.source_clip.file_path == "unico.mp4" for seg in matched)


def test_match_segments_to_windows_returns_empty_for_no_windows_or_segments():
    assert match_segments_to_windows([], []) == []
    beat_info = BeatInfo(tempo_bpm=120.0, beats=[])
    assert compute_intensity_windows(beat_info, total_duration=0.0) == []
