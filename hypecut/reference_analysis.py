import subprocess
import tempfile
from pathlib import Path

from hypecut.beat_detection import detect_beats
from hypecut.scene_detector import detect_scenes

ON_BEAT_THRESHOLD_SEC = 0.08
CLUSTER_GAP_SEC = 0.3


def ensure_h264(video_path: str) -> str:
    """Verifica o codec de vídeo do arquivo; se não for h264 (ex: HEVC de
    iPhone/DaVinci), gera uma cópia convertida ao lado do original e
    retorna o caminho dela. Se já for h264, devolve o caminho original
    sem tocar em nada."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name", "-of", "csv=p=0", video_path],
        capture_output=True, text=True, check=True,
    )
    codec = probe.stdout.strip()
    if codec == "h264":
        return video_path

    src = Path(video_path)
    out_path = str(src.with_name(f"{src.stem} (h264){src.suffix}"))
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path,
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out_path],
        check=True, capture_output=True,
    )
    return out_path


def cross_reference_cuts_and_beats(cut_times: list[float], beats: list[float]) -> list[dict]:
    """Pareia cada corte real com o beat real mais próximo. Função pura
    (sem I/O) pra poder ser testada sem precisar de vídeo/áudio de
    verdade."""
    template_cuts = []
    prev = 0.0
    for c in cut_times:
        nearest_beat = min(beats, key=lambda b: abs(b - c)) if beats else None
        offset = round(c - nearest_beat, 3) if nearest_beat is not None else None
        template_cuts.append({
            "cut_time": round(c, 3),
            "duration_since_previous_cut": round(c - prev, 3),
            "nearest_beat_time": round(nearest_beat, 3) if nearest_beat is not None else None,
            "offset_from_beat": offset,
            "on_beat": (abs(offset) <= ON_BEAT_THRESHOLD_SEC) if offset is not None else False,
        })
        prev = c
    return template_cuts


def find_clusters(template_cuts: list[dict], min_size: int = 3) -> list[dict]:
    """Agrupa cortes consecutivos separados por menos de CLUSTER_GAP_SEC —
    identifica rajadas de micro-cortes (estrobo/glitch) automaticamente."""
    if not template_cuts:
        return []
    clusters = [[template_cuts[0]]]
    for t in template_cuts[1:]:
        if t["duration_since_previous_cut"] < CLUSTER_GAP_SEC:
            clusters[-1].append(t)
        else:
            clusters.append([t])
    return [
        {"start": cl[0]["cut_time"], "end": cl[-1]["cut_time"], "count": len(cl)}
        for cl in clusters if len(cl) >= min_size
    ]


def _extract_audio_wav(video_path: str, out_wav_path: str) -> None:
    # librosa (via soundfile/libsndfile) não lê áudio de dentro de um
    # container de vídeo (mp4/mov) diretamente — precisa de um arquivo de
    # áudio de verdade primeiro, mesma etapa que sempre fizemos na mão.
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-vn",
         "-acodec", "pcm_s16le", "-ar", "22050", "-ac", "1", out_wav_path],
        check=True, capture_output=True,
    )


def analyze_reference_video(video_path: str, content_category: str = "", emotion_category: str = "") -> dict:
    """Pipeline de análise objetiva completo — sem depender de nenhum MCP
    externo, só dos módulos que o próprio HypeCut já usa pra pontuar
    clipes de verdade (scene_detector + beat_detection)."""
    video_path = ensure_h264(video_path)

    scenes = detect_scenes(video_path)
    if scenes:
        cut_times = sorted({round(scenes[0][0], 3)} | {round(end, 3) for _, end in scenes})
    else:
        cut_times = []

    with tempfile.TemporaryDirectory() as tmp_dir:
        audio_wav_path = str(Path(tmp_dir) / "audio.wav")
        _extract_audio_wav(video_path, audio_wav_path)
        beat_info = detect_beats(audio_wav_path)

    template_cuts = cross_reference_cuts_and_beats(cut_times, beat_info.beats)
    on_beat_count = sum(1 for t in template_cuts if t["on_beat"])

    return {
        "source_video": Path(video_path).name,
        "content_category": content_category,
        "emotion_category": emotion_category,
        "music_tempo_bpm": beat_info.tempo_bpm,
        "cuts": template_cuts,
        "cut_count": len(template_cuts),
        "avg_cut_duration": (
            round(sum(t["duration_since_previous_cut"] for t in template_cuts) / len(template_cuts), 3)
            if template_cuts else 0.0
        ),
        "on_beat_ratio": round(on_beat_count / len(template_cuts), 3) if template_cuts else 0.0,
        "clusters_3plus": find_clusters(template_cuts),
    }
