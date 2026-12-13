from dataclasses import dataclass

from hypecut.beat_detection import BeatInfo
from hypecut.scoring.base import ScoredSegment


@dataclass
class TimelineWindow:
    start_sec: float
    end_sec: float
    target_intensity: float  # 0..1 — mais alto = trecho mais rapido/energetico da musica


def compute_intensity_windows(beat_info: BeatInfo, total_duration: float, window_sec: float = 2.0) -> list[TimelineWindow]:
    """Divide [0, total_duration) em janelas fixas e estima a intensidade
    musical de cada uma pela densidade local de batidas (mais batidas
    dentro da janela = trecho mais rapido/energetico da musica)."""
    windows: list[TimelineWindow] = []
    t = 0.0
    while t < total_duration:
        end = min(t + window_sec, total_duration)
        beats_in_window = [b for b in beat_info.beats if t <= b < end]
        density = len(beats_in_window) / max(end - t, 0.001)
        windows.append(TimelineWindow(start_sec=t, end_sec=end, target_intensity=density))
        t = end

    max_density = max((w.target_intensity for w in windows), default=0.0) or 1.0
    for w in windows:
        w.target_intensity = round(w.target_intensity / max_density, 3)
    return windows


def _visual_energy(segment: ScoredSegment) -> float:
    # Nao pontua nada de novo — so reaproveita o que os Motores A/B/C ja
    # calcularam por frame (nitidez + movimento), como o item #14 pede.
    return segment.motion_norm + segment.sharpness_norm


def match_segments_to_windows(
    scored_segments: list[ScoredSegment], windows: list[TimelineWindow]
) -> list[ScoredSegment]:
    """Pareia, por ranking, os segmentos de maior energia visual com as
    janelas de maior intensidade musical: janela de BPM alto recebe o
    clipe de maior energia disponivel; janela calma recebe clipe calmo.
    Retorna os segmentos escolhidos na ORDEM CRONOLOGICA das janelas."""
    if not scored_segments or not windows:
        return []

    ranked_segments = sorted(scored_segments, key=_visual_energy)
    windows_by_intensity = sorted(range(len(windows)), key=lambda i: windows[i].target_intensity)

    num_segments = len(ranked_segments)
    num_windows = len(windows_by_intensity)
    chosen_by_window_index: dict[int, ScoredSegment] = {}
    for rank, window_index in enumerate(windows_by_intensity):
        # Interpola a posicao no ranking de energia proporcional a posicao
        # no ranking de intensidade — funciona tanto com mais janelas do
        # que segmentos (reaproveita clipes) quanto o contrario.
        segment_index = round(rank * (num_segments - 1) / (num_windows - 1)) if num_windows > 1 else 0
        chosen_by_window_index[window_index] = ranked_segments[segment_index]

    return [chosen_by_window_index[i] for i in sorted(chosen_by_window_index)]
