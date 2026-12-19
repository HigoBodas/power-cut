from hypecut.scoring.base import SourceClip


class ResolveConnectionError(Exception):
    pass


def get_resolve_app():
    try:
        import DaVinciResolveScript as dvr
    except ImportError as exc:
        raise ResolveConnectionError(
            "Não foi possível importar DaVinciResolveScript. Verifique se o "
            "DaVinci Resolve Studio está instalado e as variáveis de ambiente "
            "RESOLVE_SCRIPT_LIB/RESOLVE_SCRIPT_API estão configuradas."
        ) from exc

    resolve = dvr.scriptapp("Resolve")
    if resolve is None:
        raise ResolveConnectionError(
            "DaVinci Resolve não respondeu. Abra o Resolve antes de usar o HypeCut."
        )
    return resolve


def get_current_project(resolve_app):
    project_manager = resolve_app.GetProjectManager()
    project = project_manager.GetCurrentProject()
    if project is None:
        raise ResolveConnectionError("Nenhum projeto aberto no DaVinci Resolve.")
    return project


def list_bin_names(project) -> list[str]:
    root_folder = project.GetMediaPool().GetRootFolder()
    return [sub.GetName() for sub in root_folder.GetSubFolderList()]


def _find_bin(project, bin_name: str):
    root_folder = project.GetMediaPool().GetRootFolder()
    for sub in root_folder.GetSubFolderList():
        if sub.GetName() == bin_name:
            return sub
    return None


def list_clips_in_bin(project, bin_name: str) -> list[SourceClip]:
    target = _find_bin(project, bin_name)
    if target is None:
        raise ResolveConnectionError(f"Bin '{bin_name}' não encontrada no projeto.")

    clips = []
    for item in target.GetClipList():
        props = item.GetClipProperty()
        file_path = props.get("File Path", "")
        if not file_path:
            continue
        clips.append(SourceClip(media_pool_item=item, file_path=file_path, name=props.get("Clip Name", "")))
    return clips


def list_clips_in_timeline(timeline) -> list[SourceClip]:
    clips = []
    seen_paths = set()
    track_count = timeline.GetTrackCount("video")
    for track_index in range(1, track_count + 1):
        items = timeline.GetItemListInTrack("video", track_index) or []
        for item in items:
            media_pool_item = item.GetMediaPoolItem()
            if media_pool_item is None:
                continue
            props = media_pool_item.GetClipProperty()
            file_path = props.get("File Path", "")
            if not file_path or file_path in seen_paths:
                continue
            seen_paths.add(file_path)
            clips.append(
                SourceClip(media_pool_item=media_pool_item, file_path=file_path, name=props.get("Clip Name", ""))
            )
    return clips


def ensure_preview_bin(project, bin_name: str = "HypeCut · Prévias"):
    existing = _find_bin(project, bin_name)
    if existing is not None:
        return existing
    media_pool = project.GetMediaPool()
    return media_pool.AddSubFolder(media_pool.GetRootFolder(), bin_name)


def safe_timeline_name(name: str) -> str:
    """O Resolve recusa barra no nome da timeline (DuplicateTimeline/SetName falham)."""
    return name.replace("/", "-").replace("\\", "-")


def duplicate_timeline(timeline, new_name: str):
    new_name = safe_timeline_name(new_name)
    duplicate = timeline.DuplicateTimeline(new_name)
    if duplicate is None:
        raise ResolveConnectionError(f"Falha ao duplicar a timeline para '{new_name}'.")
    return duplicate


def duplicate_current_timeline(project, new_name: str):
    timeline = project.GetCurrentTimeline()
    if timeline is None:
        raise ResolveConnectionError("Nenhuma timeline ativa para duplicar.")
    return duplicate_timeline(timeline, new_name)


def clear_timeline(timeline) -> None:
    for track_type in ("video", "audio"):
        track_count = timeline.GetTrackCount(track_type)
        for track_index in range(1, track_count + 1):
            items = timeline.GetItemListInTrack(track_type, track_index)
            if items:
                timeline.DeleteClips(items)


def append_segments(project, timeline, segments) -> None:
    project.SetCurrentTimeline(timeline)
    media_pool = project.GetMediaPool()
    for segment in segments:
        fps = float(segment.source_clip.media_pool_item.GetClipProperty().get("FPS", 30))
        clip_info = {
            "mediaPoolItem": segment.source_clip.media_pool_item,
            "startFrame": int(segment.start_sec * fps),
            "endFrame": int(segment.end_sec * fps),
        }
        media_pool.AppendToTimeline([clip_info])


def apply_transitions_best_effort(timeline, transition_name: str = "Cross Dissolve") -> int:
    # NOTE: the public Resolve scripting API does not document a stable method
    # for inserting transitions. This best-effort call only applies a
    # transition when the running Resolve version happens to expose
    # `TimelineItem.AddTransition`; otherwise it silently falls back to the
    # hard cuts already in place, per the spec's error-handling rules.
    applied = 0
    track_count = timeline.GetTrackCount("video")
    for track_index in range(1, track_count + 1):
        items = timeline.GetItemListInTrack("video", track_index) or []
        for item in items:
            add_transition = getattr(item, "AddTransition", None)
            if add_transition is None:
                continue
            try:
                if add_transition(transition_name):
                    applied += 1
            except Exception:
                continue
    return applied


def rename_timeline(timeline, new_name: str) -> None:
    timeline.SetName(safe_timeline_name(new_name))


def delete_timeline(project, timeline) -> None:
    project.GetMediaPool().DeleteTimelines([timeline])


def add_marker(timeline, frame: int, color: str, name: str, note: str = "", duration: int = 1) -> bool:
    """Adiciona um marcador na timeline (área de timecode/segundos no topo do
    Resolve). Ao contrário da automação de áudio, AddMarker é parte estável
    e bem documentada da API pública — cores válidas incluem "Blue", "Red",
    "Yellow", "Green", entre outras strings fixas do Resolve."""
    return timeline.AddMarker(frame, color, name, note, duration)


def mark_structure_points(timeline, fps: float, points: list[tuple[float, str, str, str]]) -> int:
    """points: lista de (position_sec, color, name, note). Marca cada ponto
    na timeline sem tocar em nenhum clipe de vídeo/áudio — só sinaliza pra
    onde o editor deve olhar na hora de refinar manualmente."""
    added = 0
    for position_sec, color, name, note in points:
        if add_marker(timeline, int(round(position_sec * fps)), color, name, note):
            added += 1
    return added


def append_audio_clip_best_effort(project, timeline, audio_path: str, track_index: int = 1):
    """Importa audio_path na Media Pool e tenta posicioná-lo numa trilha de
    áudio da timeline.

    CONFIRMADO contra uma instância real do DaVinci Resolve Studio
    (2026-09-07): ImportMedia + AppendToTimeline com mediaType=2 importa o
    áudio na Media Pool e posiciona ele de verdade numa trilha da
    timeline. Mantido com sufixo "_best_effort" no nome porque ainda
    levanta ResolveConnectionError em vez de falhar silenciosamente caso
    uma versão futura do Resolve mude esse comportamento.
    """
    project.SetCurrentTimeline(timeline)
    media_pool = project.GetMediaPool()

    try:
        imported = media_pool.ImportMedia([audio_path])
    except Exception as exc:
        raise ResolveConnectionError(f"Falha ao importar áudio '{audio_path}': {exc}") from exc
    if not imported:
        raise ResolveConnectionError(f"Import de áudio '{audio_path}' voltou vazio.")
    audio_item = imported[0]

    clip_info = {
        "mediaPoolItem": audio_item,
        "mediaType": 2,
        "trackIndex": track_index,
    }
    try:
        media_pool.AppendToTimeline([clip_info])
    except Exception as exc:
        raise ResolveConnectionError(f"Falha ao posicionar o áudio na timeline: {exc}") from exc
    return audio_item


def try_import_srt_to_media_pool(project, srt_path: str):
    # NOTE: pesquisei antes de escrever isso (ver conversa) — a API pública de
    # scripting do Resolve NÃO tem um método documentado tipo "ImportSubtitle"
    # ou "ImportSRT". `ImportIntoTimeline` é só pra AAF/EDL/XML/FCPXML/DRT/OTIO.
    # Nem um projeto de automação dedicado no GitHub conseguiu automatizar essa
    # etapa — ele também parou aqui e pediu ação manual do usuário.
    #
    # Isso aqui tenta o caminho mais plausível (ImportMedia, que é genérico e
    # aceita qualquer arquivo de mídia) na esperança de que o Resolve trate o
    # .srt como um clipe de legenda importável — mas isso NÃO está confirmado
    # em nenhuma fonte que encontrei. Trate como best-effort de verdade: se
    # falhar ou vier vazio, a legenda já está pronta em disco pra importar à
    # mão (Media Pool → botão direito → Import Media, ou arrastar o .srt pra
    # dentro do Resolve).
    media_pool = project.GetMediaPool()
    try:
        itens = media_pool.ImportMedia([srt_path])
    except Exception as exc:
        raise ResolveConnectionError(f"Falha ao tentar importar '{srt_path}' na Media Pool: {exc}") from exc
    return itens or None
