import re
import subprocess

import pytest

from hypecut.audio_processing import build_ducked_audio, AudioProcessingError


def _rms_level_db(path: str, start: float, end: float) -> float:
    """RMS level (dBFS) of a window of the audio file, via ffmpeg's astats."""
    cmd = [
        "ffmpeg", "-i", path,
        "-af", f"atrim=start={start}:end={end},astats=metadata=0:reset=1",
        "-f", "null", "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    match = re.search(r"RMS level dB:\s*(-?[\d.]+|-inf)", result.stderr)
    assert match, f"não achei 'RMS level dB' na saída do ffmpeg:\n{result.stderr}"
    value = match.group(1)
    return float("-999") if value == "-inf" else float(value)


@pytest.fixture
def constant_tone(tmp_path):
    path = str(tmp_path / "tone.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
            path,
        ],
        capture_output=True, check=True,
    )
    return path


def test_build_ducked_audio_lowers_volume_only_inside_the_duck_window(constant_tone, tmp_path):
    output_path = str(tmp_path / "ducked.wav")

    build_ducked_audio(
        constant_tone, output_path,
        duck_start_sec=2.0, duck_end_sec=4.0,
        low_volume=0.2, transition_sec=0.3,
    )

    before_db = _rms_level_db(output_path, 0.0, 1.0)
    inside_db = _rms_level_db(output_path, 2.5, 3.5)
    after_db = _rms_level_db(output_path, 4.5, 5.5)

    # low_volume=0.2 é uma redução de ~14 dB (20*log10(0.2)) — exigimos pelo
    # menos 6 dB de diferença real pra não ficar refém de arredondamento.
    assert inside_db < before_db - 6.0
    assert inside_db < after_db - 6.0
    # Fora do trecho, o volume deve ter voltado a algo próximo do original.
    assert abs(after_db - before_db) < 2.0


def test_build_ducked_audio_rejects_invalid_window(constant_tone, tmp_path):
    output_path = str(tmp_path / "ducked.wav")

    with pytest.raises(ValueError):
        build_ducked_audio(constant_tone, output_path, duck_start_sec=3.0, duck_end_sec=2.0)


def test_build_ducked_audio_raises_audio_processing_error_for_bad_input(tmp_path):
    output_path = str(tmp_path / "ducked.wav")

    with pytest.raises(AudioProcessingError):
        build_ducked_audio(
            str(tmp_path / "does_not_exist.wav"), output_path,
            duck_start_sec=1.0, duck_end_sec=2.0,
        )
