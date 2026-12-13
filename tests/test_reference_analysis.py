import math
import struct
import subprocess
import wave

import cv2
import numpy as np
import pytest

from hypecut.reference_analysis import (
    analyze_reference_video,
    cross_reference_cuts_and_beats,
    ensure_h264,
    find_clusters,
)


def test_cross_reference_pairs_each_cut_with_the_nearest_beat():
    cuts = [2.0, 5.0]
    beats = [1.0, 2.05, 3.0, 4.0, 4.98, 6.0]

    result = cross_reference_cuts_and_beats(cuts, beats)

    assert result[0]["nearest_beat_time"] == 2.05
    assert result[0]["offset_from_beat"] == pytest.approx(-0.05)
    assert result[0]["on_beat"] is True
    assert result[1]["nearest_beat_time"] == 4.98
    assert result[1]["on_beat"] is True


def test_cross_reference_flags_far_cuts_as_not_on_beat():
    result = cross_reference_cuts_and_beats([2.0], [1.0, 5.0])
    assert result[0]["on_beat"] is False


def test_find_clusters_groups_only_runs_of_three_or_more_close_cuts():
    template_cuts = cross_reference_cuts_and_beats(
        [0.0, 0.08, 0.16, 5.0, 5.5, 9.0, 9.05, 9.1],
        beats=[],
    )
    clusters = find_clusters(template_cuts)

    assert len(clusters) == 2
    assert clusters[0] == {"start": 0.0, "end": 0.16, "count": 3}
    assert clusters[1] == {"start": 9.0, "end": 9.1, "count": 3}


def test_find_clusters_returns_empty_for_no_cuts():
    assert find_clusters([]) == []


@pytest.fixture
def synthetic_reference_video(tmp_path):
    # Video: metade estatica, metade dinamica (gera um corte de cena real
    # detectavel pelo PySceneDetect), h264 direto (nao precisa de
    # conversao). Audio: clique percussivo a cada 0.5s (120 BPM).
    video_no_audio = str(tmp_path / "video_only.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"avc1")
    writer = cv2.VideoWriter(video_no_audio, fourcc, 24.0, (160, 120))
    static_frame = np.full((120, 160, 3), 60, dtype=np.uint8)
    for _ in range(48):
        writer.write(static_frame)
    rng = np.random.default_rng(seed=3)
    for _ in range(48):
        writer.write(rng.integers(0, 255, size=(120, 160, 3), dtype=np.uint8))
    writer.release()

    audio_path = str(tmp_path / "audio.wav")
    sr = 22050
    duration_sec = 4.0
    samples = [0.0] * int(sr * duration_sec)
    t = 0.0
    while t < duration_sec:
        start = int(t * sr)
        for i in range(int(0.05 * sr)):
            idx = start + i
            if idx >= len(samples):
                break
            decay = math.exp(-i / (0.01 * sr))
            samples[idx] += decay * math.sin(2 * math.pi * 1000 * i / sr)
        t += 0.5
    with wave.open(audio_path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples))

    muxed_path = str(tmp_path / "reference.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_no_audio, "-i", audio_path,
         "-c:v", "copy", "-c:a", "aac", "-shortest", muxed_path],
        capture_output=True, check=True,
    )
    return muxed_path


def test_analyze_reference_video_end_to_end(synthetic_reference_video):
    template = analyze_reference_video(synthetic_reference_video, content_category="teste", emotion_category="sintetico")

    assert template["content_category"] == "teste"
    assert template["emotion_category"] == "sintetico"
    assert template["cut_count"] >= 1
    assert 60.0 <= template["music_tempo_bpm"] <= 180.0
    assert "on_beat_ratio" in template
    assert isinstance(template["clusters_3plus"], list)


def test_ensure_h264_returns_same_path_when_already_h264(synthetic_reference_video):
    assert ensure_h264(synthetic_reference_video) == synthetic_reference_video
