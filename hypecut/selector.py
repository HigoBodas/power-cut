from dataclasses import dataclass

from hypecut.scoring.base import ScoredSegment

CUT_MIN_SEC = 0.3
CUT_MAX_SEC = 1.0

# As 3 opções usam critérios diferentes de verdade — não só um limite de
# "quantos segmentos por clipe" diferente (que, com pouca variedade de
# material, acabava sempre escolhendo os mesmos segmentos e dando a mesma
# pontuação nas 3). Cada perfil recombina os componentes (sharpness/motion/
# face) que o motor já calculou, com pesos diferentes — sem reanalisar o
# vídeo de novo, então não custa CPU/GPU extra nenhum.
CRITERIA_PROFILES = [
    {"key": "balanced", "label": "Equilibrado", "weights": {"sharpness": 0.3, "motion": 0.4, "face": 0.3}},
    {"key": "action", "label": "Ação", "weights": {"sharpness": 0.15, "motion": 0.65, "face": 0.2}},
    {"key": "closeup", "label": "Close/Rosto", "weights": {"sharpness": 0.2, "motion": 0.15, "face": 0.65}},
]


@dataclass
class CutOption:
    label: str
    segments: list[ScoredSegment]
    overall_score: float
    color_band: str


def score_to_band(score: float) -> str:
    if score >= 90:
        return "azul"
    if score >= 80:
        return "amarelo"
    if score >= 70:
        return "branco"
    return "vermelho"


def _weighted_score(segment: ScoredSegment, weights: dict[str, float]) -> float:
    combined = (
        weights["sharpness"] * segment.sharpness_norm
        + weights["motion"] * segment.motion_norm
        + weights["face"] * segment.face_norm
    )
    return round(combined * 100, 1)


def _trim_segment(segment: ScoredSegment, effective_score: float) -> ScoredSegment:
    duration = segment.end_sec - segment.start_sec
    trimmed_duration = max(CUT_MIN_SEC, min(CUT_MAX_SEC, duration))
    return ScoredSegment(
        source_clip=segment.source_clip,
        start_sec=segment.start_sec,
        end_sec=segment.start_sec + trimmed_duration,
        score=effective_score,
        is_drone=segment.is_drone,
        sharpness_norm=segment.sharpness_norm,
        motion_norm=segment.motion_norm,
        face_norm=segment.face_norm,
    )


def _duration(segments: list[ScoredSegment]) -> float:
    return sum(s.end_sec - s.start_sec for s in segments)


def _pick_with_rule(
    scored_segments: list[ScoredSegment],
    target_range: tuple[float, float],
    max_per_clip: int,
    weights: dict[str, float],
) -> list[ScoredSegment]:
    # Recalcula o score de cada segmento com os pesos deste critério — não
    # reanalisa nada, só reponderar os componentes (sharpness/motion/face)
    # que já foram extraídos do vídeo uma única vez.
    rescored = [(seg, _weighted_score(seg, weights)) for seg in scored_segments]
    ordered = sorted(rescored, key=lambda pair: pair[1], reverse=True)
    non_drone = [pair for pair in ordered if not pair[0].is_drone]
    drones = [pair for pair in ordered if pair[0].is_drone]

    chosen: list[ScoredSegment] = []
    per_clip_count: dict[str, int] = {}
    drone_cursor = 0
    _, max_target = target_range

    for segment, effective_score in non_drone:
        if _duration(chosen) >= max_target:
            break
        clip_key = segment.source_clip.file_path
        if per_clip_count.get(clip_key, 0) >= max_per_clip:
            continue
        if chosen and chosen[-1].source_clip.file_path == clip_key:
            continue

        chosen.append(_trim_segment(segment, effective_score))
        per_clip_count[clip_key] = per_clip_count.get(clip_key, 0) + 1

        if len(chosen) % 4 == 0 and drone_cursor < len(drones):
            drone, drone_score = drones[drone_cursor]
            drone_cursor += 1
            if _duration(chosen) < max_target:
                chosen.append(_trim_segment(drone, drone_score))

    return chosen


def _overall_score(segments: list[ScoredSegment]) -> float:
    if not segments:
        return 0.0
    return round(sum(s.score for s in segments) / len(segments), 1)


def generate_options(
    scored_segments: list[ScoredSegment],
    target_duration_range: tuple[float, float],
    num_options: int = 3,
) -> list[CutOption]:
    profiles = CRITERIA_PROFILES[:num_options]
    options = []
    for i, profile in enumerate(profiles):
        # max_per_clip varia junto (3 -> 2 -> 1): além do critério de
        # pontuação diferente, cada opção seguinte também força um pouco
        # mais de variedade entre clipes.
        max_per_clip = 3 - i if 3 - i >= 1 else 1
        segments = _pick_with_rule(scored_segments, target_duration_range, max_per_clip, profile["weights"])
        overall = _overall_score(segments)
        options.append(
            CutOption(
                label=f"Opção {i + 1} — {profile['label']}",
                segments=segments,
                overall_score=overall,
                color_band=score_to_band(overall),
            )
        )
    return options
