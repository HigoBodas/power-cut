from dataclasses import dataclass


@dataclass
class BeatInfo:
    tempo_bpm: float
    beats: list[float]


def detect_beats(audio_path: str) -> BeatInfo:
    """Detecta o andamento (BPM) e os timestamps reais das batidas de uma
    trilha de música — mesma técnica validada manualmente (Antigravity +
    librosa) ao longo da análise dos vídeos de referência deste projeto.

    Usado só quando o usuário liga o toggle de sincronia com música (item
    #1 do backlog) — o pipeline visual do HypeCut continua funcionando sem
    nenhum áudio por padrão.
    """
    import librosa

    y, sr = librosa.load(audio_path)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    tempo_value = float(tempo[0]) if hasattr(tempo, "__len__") else float(tempo)
    return BeatInfo(tempo_bpm=round(tempo_value, 2), beats=[round(float(b), 3) for b in beat_times])
