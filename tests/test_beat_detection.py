import math
import wave
import struct

import pytest

from hypecut.beat_detection import detect_beats, BeatInfo


@pytest.fixture
def clicktrack_120bpm(tmp_path):
    # Um clique percussivo (ataque nitido + decaimento rapido) a cada 0.5s
    # (120 BPM exatos) por 8 segundos — sintetizado direto em PCM, sem
    # depender de filtros do ffmpeg que nao geram transiente real.
    path = str(tmp_path / "click.wav")
    sr = 22050
    duration_sec = 8.0
    beat_interval = 0.5
    click_duration = 0.05

    samples = [0.0] * int(sr * duration_sec)
    t = 0.0
    while t < duration_sec:
        start = int(t * sr)
        for i in range(int(click_duration * sr)):
            idx = start + i
            if idx >= len(samples):
                break
            decay = math.exp(-i / (0.01 * sr))
            samples[idx] += decay * math.sin(2 * math.pi * 1000 * i / sr)
        t += beat_interval

    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
        wf.writeframes(frames)
    return path


def test_detect_beats_returns_tempo_and_beat_timestamps(clicktrack_120bpm):
    result = detect_beats(clicktrack_120bpm)

    assert isinstance(result, BeatInfo)
    assert 60.0 <= result.tempo_bpm <= 180.0
    assert len(result.beats) > 3
    assert all(isinstance(b, float) for b in result.beats)
    # Beats crescentes e dentro da duração do arquivo.
    assert result.beats == sorted(result.beats)
    assert result.beats[-1] <= 8.0
