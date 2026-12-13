from hypecut.scoring.base import SourceClip, ScoredSegment
from hypecut.selector import CutOption
from hypecut.timeline_builder import (
    build_candidate_timelines,
    finalize_choice,
    build_tension_release_timeline,
    build_energy_matched_timeline,
)
from hypecut.beat_detection import BeatInfo
from tests.test_resolve_connector import FakeProject, FakeMediaPoolItem, FakeTimeline


def _option(label, score, file_path="/a.mp4"):
    clip = SourceClip(media_pool_item=FakeMediaPoolItem(file_path, file_path, fps=30), file_path=file_path, name=file_path)
    segment = ScoredSegment(source_clip=clip, start_sec=0.0, end_sec=0.5, score=score, is_drone=False)
    return CutOption(label=label, segments=[segment], overall_score=score, color_band="azul")


def test_build_candidate_timelines_creates_one_timeline_per_option():
    project = FakeProject()
    options = [_option("Opção 1", 94), _option("Opção 2", 81)]

    candidates = build_candidate_timelines(project, options)

    assert len(candidates) == 2
    names = [name for name, _ in candidates]
    assert "HypeCut · Opção 1 (94pts)" in names
    assert "HypeCut · Opção 2 (81pts)" in names
    assert len(project.media_pool.appended) == 2


def test_build_candidate_timelines_duplicates_from_the_same_source_not_chained():
    project = FakeProject()
    options = [_option("Opção 1", 94), _option("Opção 2", 81)]

    candidates = build_candidate_timelines(project, options)

    for _name, timeline in candidates:
        assert timeline.duplicated_as is None


def test_finalize_choice_renames_chosen_and_keeps_the_rest_intact():
    # Comportamento atual é deliberado (ver comentário em finalize_choice):
    # apagar as não-escolhidas forçava reprocessar tudo do zero só pra
    # recuperar uma opção descartada. Agora elas ficam no projeto, intactas.
    project = FakeProject()
    options = [_option("Opção 1", 94), _option("Opção 2", 81), _option("Opção 3", 72)]
    candidates = build_candidate_timelines(project, options)
    chosen_name = candidates[0][0]

    finalize_choice(project, candidates, chosen_name, "Reinauguração · Gancho Final")

    chosen_timeline = candidates[0][1]
    assert chosen_timeline.GetName() == "Reinauguração · Gancho Final"
    assert len(project.media_pool.deleted_timelines) == 0
    for name, timeline in candidates[1:]:
        assert timeline.GetName() == name


def test_build_tension_release_timeline_appends_clips_music_and_structure_markers():
    project = FakeProject()
    timeline = FakeTimeline("candidate")
    music_path = "/music.wav"  # nunca é aberto/processado — só referenciado

    def _segment(start, end):
        clip = SourceClip(media_pool_item=FakeMediaPoolItem("/a.mp4", "a.mp4", fps=24), file_path="/a.mp4", name="a.mp4")
        return ScoredSegment(source_clip=clip, start_sec=start, end_sec=end, score=90.0, is_drone=False)

    build_up = [_segment(0.0, 1.0), _segment(0.0, 1.0)]  # 2s de build-up
    climax = _segment(0.0, 2.0)  # 2s de clímax

    build_tension_release_timeline(project, timeline, build_up, climax, music_path, pause_for_speech_sec=1.0)

    # Os 3 segmentos (2 build-up + 1 clímax) foram apendados na V — a música
    # entra intacta, sem gerar nenhum arquivo novo nem passar pelo ffmpeg.
    video_appends = [a for a in project.media_pool.appended if "startFrame" in a]
    assert len(video_appends) == 3
    assert project.media_pool.imported_paths == [music_path]
    audio_appends = [a for a in project.media_pool.appended if a.get("mediaType") == 2]
    assert len(audio_appends) == 1

    # Build-up (2s) -> clímax (2s, termina em 4s) -> pausa de 1s (termina em
    # 5s) -> clímax retomado (2s, termina em 7s) -> final.
    assert [m["color"] for m in timeline.markers] == ["Blue", "Red", "Yellow", "Red", "Green"]
    assert [m["frame"] for m in timeline.markers] == [
        0,
        int(2.0 * 24),
        int(4.0 * 24),
        int(5.0 * 24),
        int(7.0 * 24),
    ]


def test_build_energy_matched_timeline_appends_matched_clips_and_music():
    project = FakeProject()
    timeline = FakeTimeline("candidate")

    def _segment(name, motion, sharpness):
        clip = SourceClip(media_pool_item=FakeMediaPoolItem(name, name, fps=30), file_path=name, name=name)
        return ScoredSegment(
            source_clip=clip, start_sec=0.0, end_sec=1.0, score=0.0, is_drone=False,
            sharpness_norm=sharpness, motion_norm=motion, face_norm=0.0,
        )

    calm_segment = _segment("calmo.mp4", motion=0.1, sharpness=0.2)
    energetic_segment = _segment("energia.mp4", motion=0.9, sharpness=0.8)
    beat_info = BeatInfo(tempo_bpm=120.0, beats=[1.0, 2.2, 2.6, 3.0, 3.4])

    build_energy_matched_timeline(
        project, timeline, [calm_segment, energetic_segment], beat_info,
        target_duration_sec=4.0, music_path="/music.mp3", window_sec=2.0,
    )

    video_appends = [a for a in project.media_pool.appended if "startFrame" in a]
    assert len(video_appends) == 2
    audio_appends = [a for a in project.media_pool.appended if a.get("mediaType") == 2]
    assert len(audio_appends) == 1
    assert project.media_pool.imported_paths == ["/music.mp3"]


def test_build_energy_matched_timeline_works_without_music():
    project = FakeProject()
    timeline = FakeTimeline("candidate")
    clip = SourceClip(media_pool_item=FakeMediaPoolItem("/a.mp4", "a.mp4", fps=30), file_path="/a.mp4", name="a.mp4")
    segment = ScoredSegment(source_clip=clip, start_sec=0.0, end_sec=1.0, score=0.0, is_drone=False)
    beat_info = BeatInfo(tempo_bpm=120.0, beats=[1.0])

    build_energy_matched_timeline(project, timeline, [segment], beat_info, target_duration_sec=2.0)

    assert len(project.media_pool.appended) == 1
    assert project.media_pool.imported_paths == []
