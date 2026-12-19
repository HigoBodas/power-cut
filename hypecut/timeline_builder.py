from hypecut import resolve_connector as rc
from hypecut.beat_detection import BeatInfo
from hypecut.energy_matching import compute_intensity_windows, match_segments_to_windows


def build_candidate_timelines(project, options) -> list[tuple[str, object]]:
    rc.ensure_preview_bin(project)
    source_timeline = project.GetCurrentTimeline()
    if source_timeline is None:
        raise rc.ResolveConnectionError("Nenhuma timeline ativa para duplicar.")
    created = []
    for option in options:
        candidate_name = rc.safe_timeline_name(f"HypeCut · {option.label} ({option.overall_score:.0f}pts)")
        timeline = rc.duplicate_timeline(source_timeline, candidate_name)
        rc.clear_timeline(timeline)
        rc.append_segments(project, timeline, option.segments)
        rc.apply_transitions_best_effort(timeline)
        created.append((candidate_name, timeline))
    return created


def finalize_choice(project, candidates: list[tuple[str, object]], chosen_name: str, final_name: str) -> None:
    # Só renomeia a escolhida — as outras opções ficam no projeto, intactas.
    # Apagar as não-escolhidas (comportamento antigo) forçava reprocessar
    # todos os clipes do zero (CPU/GPU/energia) só pra recuperar uma opção
    # que já tinha sido calculada e descartada. Quem quiser limpar as que
    # não usar, apaga manualmente no Resolve quando quiser.
    for name, timeline in candidates:
        if name == chosen_name:
            rc.rename_timeline(timeline, final_name)


def build_tension_release_timeline(
    project,
    timeline,
    build_up_segments: list,
    climax_segment,
    music_path: str,
    pause_for_speech_sec: float = 2.0,
    climax_resume_sec: float | None = None,
) -> None:
    """Receita "tension_build_release_cut": N cenas de build-up seguidas do
    corte de clímax na V, com a música ORIGINAL entrando intacta (sem
    reprocessar/recomprimir) e uma sequência de marcadores na timeline
    apontando onde o editor deve focar o ajuste manual de áudio:

        Azul (build-up) -> Vermelho (clímax) -> Amarelo (pausa pra fala)
        -> Vermelho (clímax retomado) -> Verde (final)

    Decidido assim (em vez de pré-processar o volume num arquivo à parte)
    porque editar em cima de um áudio já "queimado" perde flexibilidade de
    ajuste fino depois — os marcadores só sinalizam a estrutura, quem
    decide como mixar continua sendo o editor, no Fairlight.
    """
    all_segments = list(build_up_segments) + [climax_segment]
    rc.append_segments(project, timeline, all_segments)
    rc.append_audio_clip_best_effort(project, timeline, music_path)

    fps = 30.0
    if build_up_segments:
        fps = float(build_up_segments[0].source_clip.media_pool_item.GetClipProperty().get("FPS", 30))

    build_up_end = sum(s.end_sec - s.start_sec for s in build_up_segments)
    climax_duration = climax_segment.end_sec - climax_segment.start_sec
    climax_end = build_up_end + climax_duration
    pause_end = climax_end + pause_for_speech_sec
    resume_duration = climax_resume_sec if climax_resume_sec is not None else climax_duration
    resume_end = pause_end + resume_duration

    points = [
        (0.0, "Blue", "Build-up", "Tensão subindo — cenas de preparação"),
        (build_up_end, "Red", "Clímax", "Drop / liberação de tensão"),
        (climax_end, "Yellow", "Pausa pra fala", "Espaço reservado pra fala/impacto sonoro real"),
        (pause_end, "Red", "Clímax retomado", "Energia volta depois da pausa"),
        (resume_end, "Green", "Final", "Encerramento do vídeo"),
    ]
    rc.mark_structure_points(timeline, fps, points)


def build_energy_matched_timeline(
    project,
    timeline,
    scored_segments: list,
    beat_info: BeatInfo,
    target_duration_sec: float,
    music_path: str | None = None,
    window_sec: float = 2.0,
) -> None:
    """Item #14: o editor clica "analisar timeline" e recebe os clipes ja
    posicionados no trecho certo — trecho rapido/BPM alto recebe o clipe
    de maior energia visual disponivel, trecho calmo recebe clipe calmo.

    Nao pontua nada de novo: so casa (por ranking) os scores que os
    Motores A/B/C ja calcularam por segmento contra a intensidade musical
    real medida por hypecut.beat_detection.detect_beats. Generaliza a
    receita de tensao->liberacao (build_tension_release_timeline) pra
    timeline inteira, em vez de so um bloco fixo de build-up+climax.
    """
    windows = compute_intensity_windows(beat_info, total_duration=target_duration_sec, window_sec=window_sec)
    matched_segments = match_segments_to_windows(scored_segments, windows)

    rc.append_segments(project, timeline, matched_segments)
    if music_path is not None:
        rc.append_audio_clip_best_effort(project, timeline, music_path)
