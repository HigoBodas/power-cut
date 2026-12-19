#!/usr/bin/env python3
"""PowerCut Bridge — JSON-RPC over stdio.

Long-running Python process that exposes hypecut analysis functions to
the Electron frontend.  Reads JSON messages from stdin (one per line),
writes JSON responses to stdout (one per line), logs to stderr.

Protocol:
  Request:  {"id": N, "method": "...", "params": {...}}
  Response: {"id": N, "result": {...}}   or  {"id": N, "error": {...}}
  Progress: {"id": N, "progress": {"stage": "...", "percent": 0.35, "status": "..."}}
"""

import json
import math
import os
import sys
import threading
import time
import traceback

# ── Redirect stdout early ────────────────────────────────────────────
# Imported modules (OpenCV, mediapipe, etc.) sometimes print to stdout.
# We capture the real stdout for JSON-RPC only, and redirect the
# default stdout to stderr so stray prints never corrupt the protocol.
_real_stdout = sys.stdout
sys.stdout = sys.stderr

# ── Ensure hypecut is importable ─────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Globals ──────────────────────────────────────────────────────────
_cancel_event = threading.Event()
_candidates: list[tuple[str, object]] = []
_project = None  # DaVinci Resolve project handle (set during analysis)

DURATION_RANGES = {
    "short": (15.0, 30.0),
    "medium": (30.0, 45.0),
    "ready": (45.0, 90.0),
}

PROGRESS_STAGE_BOUNDS = {
    "fetch": (0.0, 0.05),
    "scoring": (0.05, 0.75),
    "options": (0.75, 0.85),
    "timelines": (0.85, 1.0),
}

# ── Transport helpers ────────────────────────────────────────────────

def _send(msg: dict) -> None:
    """Write a single JSON message to the real stdout."""
    line = json.dumps(msg, ensure_ascii=False)
    _real_stdout.write(line + "\n")
    _real_stdout.flush()


def _respond(req_id, *, result=None, error=None) -> None:
    resp: dict = {"id": req_id}
    if error is not None:
        resp["error"] = error
    else:
        resp["result"] = result if result is not None else {}
    _send(resp)


def _progress(req_id, stage: str, percent: float, status: str, time_saved: str = None, eta: str = None) -> None:
    data = {"stage": stage, "percent": round(percent, 4), "status": status}
    if time_saved is not None:
        data["time_saved"] = time_saved
    if eta is not None:
        data["eta"] = eta
    _send({"id": req_id, "progress": data})


def _format_duration(total_seconds: float) -> str:
    total_seconds = max(0, int(total_seconds))
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    return f"{minutes}m{seconds:02d}s"


# ── Method handlers ──────────────────────────────────────────────────

def _handle_ping(req_id, _params):
    _respond(req_id, result={"status": "ok"})


def _handle_check_resolve(req_id, _params):
    from hypecut import resolve_connector as rc
    try:
        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        _respond(req_id, result={"connected": True, "project_name": project.GetName()})
    except Exception:
        _respond(req_id, result={"connected": False, "project_name": None})


def _handle_list_bins(req_id, _params):
    from hypecut import resolve_connector as rc
    try:
        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        bin_names = rc.list_bin_names(project)
        _respond(req_id, result={"bins": bin_names})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_get_timeline_info(req_id, _params):
    from hypecut import resolve_connector as rc
    try:
        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        timeline = project.GetCurrentTimeline()
        if timeline is None:
            _respond(req_id, error={"code": -1, "message": "No active timeline"})
            return
        tracks = []
        for kind in ("video", "audio"):
            count = timeline.GetTrackCount(kind)
            for i in range(1, count + 1):
                tracks.append(f"{kind[0].upper()}{i}")
        _respond(req_id, result={
            "timeline_name": timeline.GetName(),
            "tracks": tracks,
        })
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_cancel_analysis(req_id, _params):
    _cancel_event.set()
    _respond(req_id, result={"status": "cancelling"})


def _handle_analyze(req_id, params):
    """Run the full analysis pipeline in a background thread."""
    t = threading.Thread(target=_run_analysis, args=(req_id, params), daemon=True)
    t.start()
    # Response will be sent asynchronously when the pipeline finishes.


def _run_analysis(req_id, params):
    """Mirrors HypeCutApp._run_pipeline — heavy lifting in a thread."""
    global _project, _candidates

    from hypecut import resolve_connector as rc
    from hypecut.scene_detector import detect_scenes
    from hypecut.scoring.base import ScoredSegment, is_drone_clip
    from hypecut.scoring.engine_a import EngineA
    from hypecut.scoring.engine_b import EngineB
    from hypecut.scoring.engine_c import EngineC
    from hypecut.scoring import frame_metrics
    from hypecut.selector import generate_options, CutOption, score_to_band
    from hypecut.timeline_builder import build_candidate_timelines
    from hypecut.gui.presets import preset_weights_for_engine_a
    from hypecut.progress_eta import EtaEstimator, clip_weight_seconds, fill_missing_weights, format_eta

    ENGINE_CLASSES = {"A": EngineA, "B": EngineB, "C": EngineC}

    engine_key = params.get("engine", "A")
    duration_key = params.get("duration", "short")
    preset_key = params.get("preset", "standard")
    music_path = params.get("music_path")
    reference_video_path = params.get("reference_video_path")
    weights = params.get("weights")
    source = params.get("source", "timeline")
    scope = params.get("scope", "whole")

    _cancel_event.clear()

    try:
        # ── Stage 1: fetch ──────────────────────────────────────────
        _progress(req_id, "fetch", 0.0, "Conectando ao DaVinci Resolve...")

        resolve_app = rc.get_resolve_app()
        _project = rc.get_current_project(resolve_app)

        if source == "timeline":
            timeline = _project.GetCurrentTimeline()
            if timeline is None:
                _respond(req_id, error={"code": -1, "message": "Nenhuma timeline ativa no Resolve"})
                return

            if scope == "in_out":
                marks = timeline.GetMarkInOut()
                mark_in = marks.get("video", {}).get("in")
                mark_out = marks.get("video", {}).get("out")

                from hypecut.resolve_connector import SourceClip
                source_clips = []
                seen_paths = set()
                track_count = timeline.GetTrackCount("video")
                for track_index in range(1, track_count + 1):
                    items = timeline.GetItemListInTrack("video", track_index) or []
                    for item in items:
                        if mark_in is not None and item.GetEnd() <= mark_in:
                            continue
                        if mark_out is not None and item.GetStart() >= mark_out:
                            continue
                        media_pool_item = item.GetMediaPoolItem()
                        if media_pool_item is None:
                            continue
                        props = media_pool_item.GetClipProperty()
                        file_path = props.get("File Path", "")
                        if not file_path or file_path in seen_paths:
                            continue
                        seen_paths.add(file_path)
                        source_clips.append(
                            SourceClip(media_pool_item=media_pool_item, file_path=file_path, name=props.get("Clip Name", ""))
                        )
            else:
                source_clips = rc.list_clips_in_timeline(timeline)
        else:
            source_clips = rc.list_clips_in_bin(_project, source)

        _progress(req_id, "fetch", 1.0, f"{len(source_clips)} clipes encontrados")

        # ── Stage 2: scoring ────────────────────────────────────────
        engine_class = ENGINE_CLASSES[engine_key]
        if engine_key == "A":
            weights = preset_weights_for_engine_a(preset_key)
            engine = engine_class(weights=weights) if weights else engine_class()
        else:
            engine = engine_class()

        total_clips = len(source_clips)
        scored_segments: list[ScoredSegment] = []
        skipped_clips: list[str] = []
        analysis_start = time.time()
        raw_duration = 0.0

        # Tempo restante: cada clipe pesa a sua duração (clipe longo demora mais).
        clip_weights = fill_missing_weights([clip_weight_seconds(c.media_pool_item) for c in source_clips])
        eta = EtaEstimator(total_weight=sum(clip_weights))
        done_weight = 0.0
        last_report = 0.0

        def report(index, clip, partial_weight=0.0):
            elapsed = time.time() - analysis_start
            current = done_weight + partial_weight
            _progress(
                req_id, "scoring", eta.fraction(current),
                f"Analisando clipe {index}/{total_clips}: {clip.name}",
                time_saved=_format_duration(max(0.0, raw_duration - elapsed)),
                eta=format_eta(eta.remaining_seconds(current, elapsed)),
            )

        for index, clip in enumerate(source_clips, start=1):
            if _cancel_event.is_set():
                _respond(req_id, error={"code": -2, "message": "Análise cancelada"})
                return

            if index > 1:
                done_weight += clip_weights[index - 2]
            report(index, clip)
            last_report = time.time()

            try:
                scenes = detect_scenes(clip.file_path)
            except Exception:
                skipped_clips.append(clip.name)
                continue

            if scenes:
                raw_duration += scenes[-1][1]
            clip_length = scenes[-1][1] if scenes else 0.0

            for start_sec, end_sec in scenes:
                if _cancel_event.is_set():
                    _respond(req_id, error={"code": -2, "message": "Análise cancelada"})
                    return
                # Clipe longo: atualiza a barra e o tempo restante no meio dele (no máx. a cada 2 s).
                if clip_length > 0 and time.time() - last_report >= 2.0:
                    report(index, clip, clip_weights[index - 1] * min(1.0, start_sec / clip_length))
                    last_report = time.time()
                try:
                    result = engine.score_segment(clip.file_path, start_sec, end_sec)
                except Exception:
                    skipped_clips.append(clip.name)
                    continue
                is_drone = is_drone_clip(clip.name) or is_drone_clip(os.path.basename(clip.file_path))
                scored_segments.append(ScoredSegment(
                    source_clip=clip,
                    start_sec=start_sec,
                    end_sec=end_sec,
                    score=result["combined"],
                    is_drone=is_drone,
                    sharpness_norm=result["sharpness_norm"],
                    motion_norm=result["motion_norm"],
                    face_norm=result["face_norm"],
                ))

        _progress(req_id, "scoring", 1.0, "Pontuação concluída")

        if not scored_segments:
            _respond(req_id, error={"code": -3, "message": "Nenhum clipe válido encontrado"})
            return

        # ── Stage 3: options ────────────────────────────────────────
        _progress(req_id, "options", 0.0, "Gerando opções de corte...")
        target_range = DURATION_RANGES[duration_key]
        options = generate_options(scored_segments, target_range)

        # Music sync (optional)
        if music_path:
            try:
                from hypecut.beat_detection import detect_beats
                from hypecut.energy_matching import compute_intensity_windows, match_segments_to_windows
                beat_info = detect_beats(music_path)
                windows = compute_intensity_windows(beat_info, total_duration=target_range[1])
                matched = match_segments_to_windows(scored_segments, windows)
                if matched:
                    overall = round(sum(s.score for s in matched) / len(matched), 1)
                    options = options + [CutOption(
                        label="Sincronizado com música",
                        segments=matched,
                        overall_score=overall,
                        color_band=score_to_band(overall),
                    )]
            except Exception as exc:
                sys.stderr.write(f"Music sync failed: {exc}\n")

        # Rhythm Reference (optional)
        if reference_video_path:
            try:
                _progress(req_id, "options", 0.5, "Analisando vídeo de referência...")
                from hypecut.reference_analysis import analyze_reference_video
                from hypecut.rhythm_matching import match_segments_to_rhythm
                ref_profile = analyze_reference_video(reference_video_path)
                matched_rhythm = match_segments_to_rhythm(scored_segments, ref_profile, total_duration=target_range[1])
                if matched_rhythm:
                    overall = round(sum(s.score for s in matched_rhythm) / len(matched_rhythm), 1)
                    options = options + [CutOption(
                        label="Ritmo de Referência",
                        segments=matched_rhythm,
                        overall_score=overall,
                        color_band=score_to_band(overall),
                    )]
            except Exception as exc:
                sys.stderr.write(f"Rhythm reference failed: {exc}\n")

        _progress(req_id, "options", 1.0, f"{len(options)} opções geradas")

        # ── Stage 4: timelines ──────────────────────────────────────
        _progress(req_id, "timelines", 0.0, "Montando timelines no Resolve...")
        _candidates = build_candidate_timelines(_project, options)
        _progress(req_id, "timelines", 1.0, "Timelines prontas")

        # ── Build result payload ────────────────────────────────────
        elapsed = time.time() - analysis_start
        time_saved = max(0.0, raw_duration - elapsed)

        result_options = []
        for opt, (cand_name, _tl) in zip(options, _candidates):
            result_options.append({
                "label": opt.label,
                "overall_score": opt.overall_score,
                "color_band": opt.color_band,
                "candidate_name": cand_name,
            })

        _respond(req_id, result={
            "options": result_options,
            "time_saved": _format_duration(time_saved),
            "skipped_clips": sorted(set(skipped_clips)),
        })

    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc), "trace": traceback.format_exc()})
    finally:
        try:
            frame_metrics.release_cached_captures()
        except Exception:
            pass


def _handle_finalize_choice(req_id, params):
    global _project, _candidates
    from hypecut.timeline_builder import finalize_choice

    candidate_name = params.get("candidate_name", "")
    final_name = params.get("final_name", "")

    if not _candidates or _project is None:
        _respond(req_id, error={"code": -1, "message": "Nenhuma análise ativa"})
        return

    try:
        finalize_choice(_project, _candidates, candidate_name, final_name)
        _respond(req_id, result={"status": "success", "final_name": final_name})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_generate_captions(req_id, params):
    from hypecut.captions import gerar_srt
    from hypecut import resolve_connector as rc

    file_path = params.get("file_path", "")
    caption_style = params.get("style", "padrao")
    if not file_path:
        _respond(req_id, error={"code": -1, "message": "No file path provided"})
        return

    try:
        srt_path = gerar_srt(file_path, style=caption_style)

        imported = False
        try:
            resolve_app = rc.get_resolve_app()
            project = rc.get_current_project(resolve_app)
            items = rc.try_import_srt_to_media_pool(project, str(srt_path))
            imported = bool(items)
        except Exception:
            pass

        _respond(req_id, result={"srt_path": str(srt_path), "imported": imported})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_preview_media_organization(req_id, params):
    from hypecut import resolve_connector as rc
    from hypecut.media_organizer import group_clips_by_metadata
    
    try:
        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        
        # Le todos os clips da raiz para simplificar o MVP
        root_folder = project.GetMediaPool().GetRootFolder()
        clips_props = []
        for item in root_folder.GetClipList():
            props = item.GetClipProperty()
            # Store the actual item object for moving later
            # (We cannot serialize the COM object directly, so we just use it for applying)
            # Actually, we can't send COM objects over JSON. We'll just return the tree.
            # But apply_media_organization needs a way to identify clips.
            # Let's just use "Clip Name" or "File Path" as identifier.
            props["__file_path"] = props.get("File Path", "")
            clips_props.append(props)
            
        tree = group_clips_by_metadata(clips_props)
        
        # Remove __file_path before sending to UI if needed, or leave it.
        # But we must ensure the dict is serializable.
        _respond(req_id, result={"tree": tree})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_apply_media_organization(req_id, params):
    from hypecut import resolve_connector as rc
    from hypecut.media_organizer import apply_organization_to_resolve, group_clips_by_metadata
    
    try:
        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        
        # We need the COM objects to pass to MoveClips.
        # Since we couldn't send COM objects to UI, we'll just reconstruct the tree here!
        # The user just clicked "Approve" so we re-read and apply.
        root_folder = project.GetMediaPool().GetRootFolder()
        clips_props = []
        for item in root_folder.GetClipList():
            props = item.GetClipProperty()
            props["__item"] = item
            clips_props.append(props)
            
        tree = group_clips_by_metadata(clips_props)
        apply_organization_to_resolve(project, tree)
        
        _respond(req_id, result={"status": "success"})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


# ── Acabamento POWER FX ──────────────────────────────────────────────

def _resumo_plano(acoes):
    from collections import Counter
    return {
        "transitions": sum(a.kind == "transition" for a in acoes),
        "effects": sum(a.kind == "effect" for a in acoes),
        "look": next((a.name for a in acoes if a.kind == "look"), None),
        "by_name": dict(Counter(a.name for a in acoes if a.kind != "look")),
    }


def _beats_para_frames(info, fps):
    """BeatInfo (beats em segundos) -> frames da timeline."""
    return [int(round(t * fps)) for t in getattr(info, "beats", [])]


def _medir_energias(req_id, clips, itens, fps):
    """Energia bruta por clipe; qualquer falha vira 0.5 (um arquivo ruim não aborta)."""
    from hypecut.finishing import energy
    brutas = []
    for k, (c, item) in enumerate(zip(clips, itens), start=1):
        _progress(req_id, "finishing", 0.6 * k / max(len(clips), 1), f"Medindo energia {k}/{len(clips)}")
        try:
            mpi = item.GetMediaPoolItem()
            props = (mpi.GetClipProperty() or {}) if mpi else {}
            caminho = props.get("File Path", "") if isinstance(props, dict) else ""
            if not caminho:
                brutas.append(0.5)
                continue
            src_fps = float(mpi.GetClipProperty("FPS") or fps)
            ini = item.GetLeftOffset() / src_fps
            brutas.append(energy.clip_energy(caminho, ini, ini + c.length / fps))
        except Exception:
            brutas.append(0.5)
    return brutas


# Energia bruta não depende de estilo/intensidade/seed/música: guarda entre prévias e aplicações.
_CACHE_ENERGIA: dict = {}
_CACHE_ENERGIA_MAX = 16


def _chave_energia(timeline, clips, itens):
    try:
        ident = timeline.GetUniqueId()
    except Exception:
        ident = None
    if not ident:
        try:
            ident = timeline.GetName()
        except Exception:
            ident = None
    partes = []
    for c, item in zip(clips, itens):
        try:
            mpi = item.GetMediaPoolItem()
            props = (mpi.GetClipProperty() or {}) if mpi else {}
            midia = props.get("File Path", "") if isinstance(props, dict) else ""
            if not midia and mpi:
                midia = mpi.GetName()
        except Exception:
            midia = ""
        partes.append((c.start, c.end, midia))
    return (ident, tuple(partes)) if ident else None


def _montar_plano(req_id, params, timeline):
    from hypecut.finishing import applier, planner, energy
    fps = float(timeline.GetSetting("timelineFrameRate") or 24)
    clips, itens = applier.read_clips(timeline)
    chave = _chave_energia(timeline, clips, itens)
    brutas = _CACHE_ENERGIA.get(chave) if chave else None
    if brutas is None:
        brutas = _medir_energias(req_id, clips, itens, fps)
        if chave:
            if len(_CACHE_ENERGIA) >= _CACHE_ENERGIA_MAX:
                _CACHE_ENERGIA.pop(next(iter(_CACHE_ENERGIA)))
            _CACHE_ENERGIA[chave] = list(brutas)
    for c, e in zip(clips, energy.normalize(brutas)):
        c.energy = e
    beats = None
    avisos = []
    if params.get("music_path"):
        try:
            from hypecut.beat_detection import detect_beats
            beats = _beats_para_frames(detect_beats(params["music_path"]), fps)
        except Exception:
            beats = None
            avisos.append("Não deu para ler as batidas da música; segui sem elas.")
    acoes = planner.plan(clips, fps, params.get("intensity", "viral"), beats, int(params.get("seed", 0)),
                         style=params.get("style", "viral"))
    return clips, acoes, avisos


SUFIXO_ACABAMENTO = " · Acabamento"
SUFIXO_HIGHLIGHTS = " · Highlights"


SUFIXOS_DRONE = (SUFIXO_ACABAMENTO, SUFIXO_HIGHLIGHTS)


def _nome_base(nome, sufixos=(SUFIXO_ACABAMENTO,)):
    """Nome da timeline original a partir de uma cópia (só dos sufixos dados); None se não for cópia."""
    if not nome:
        return None
    cortes = [nome.index(s) for s in sufixos if s in nome]
    if not cortes:
        return None
    return nome[:min(cortes)] or None


def _achar_timeline(proj, nome):
    for i in range(1, int(proj.GetTimelineCount() or 0) + 1):
        t = proj.GetTimelineByIndex(i)
        if t is not None and t.GetName() == nome:
            return t
    return None


def _timeline_atual(params=None, sufixos=(SUFIXO_ACABAMENTO,)):
    """Timeline original: `source` se vier; senão a atual, ou a base se a atual for uma cópia de acabamento."""
    from hypecut import resolve_connector as rc
    proj = rc.get_current_project(rc.get_resolve_app())
    fonte = (params or {}).get("source")
    if fonte:
        tl = _achar_timeline(proj, fonte)
        if tl is None:
            raise RuntimeError(f"Timeline '{fonte}' não encontrada")
        return proj, tl
    tl = proj.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("Nenhuma timeline aberta no DaVinci")
    base = _nome_base(tl.GetName(), sufixos)
    if base:
        original = _achar_timeline(proj, base)
        if original is not None:
            return proj, original
    return proj, tl


def _handle_finishing_plan(req_id, params):
    try:
        _, tl = _timeline_atual(params)
        clips, acoes, avisos = _montar_plano(req_id, params, tl)
        extra = {"avisos": avisos} if avisos else {}
        _respond(req_id, result={"timeline": tl.GetName(), "clips": len(clips), **_resumo_plano(acoes), **extra})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_finishing_apply(req_id, params):
    from hypecut.finishing import applier
    from powerfx import instalar
    try:
        proj, tl = _timeline_atual(params)
        _progress(req_id, "finishing", 0.02, "Instalando a biblioteca POWER FX...")
        instalar.gerar()
        instalar.instalar()
        clips, acoes, avisos = _montar_plano(req_id, params, tl)
        _progress(req_id, "finishing", 0.7, "Criando a cópia da timeline...")
        try:
            proj.RefreshLUTList()
        except Exception:
            pass
        copia = applier.duplicate(tl)
        proj.SetCurrentTimeline(copia)
        _progress(req_id, "finishing", 0.8, "Aplicando transições e efeitos...")
        resumo = applier.apply(copia, acoes, instalar.COMPS)
        _progress(req_id, "finishing", 1.0, "Acabamento pronto")
        extra = {"avisos": avisos} if avisos else {}
        _respond(req_id, result={"timeline": tl.GetName(), "copy": copia.GetName(),
                                 "seed": int(params.get("seed", 0)), **resumo, **extra})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


# ── Highlights de drone ──────────────────────────────────────────────

def _params_drone(params):
    """(duração alvo, segundos por cena); valores fora da lista voltam ao padrão (60, 4)."""
    def pega(chave, validos, padrao):
        try:
            v = int(params.get(chave, padrao))
        except (TypeError, ValueError):
            return padrao
        return v if v in validos else padrao
    return pega("duration", (30, 60, 90), 60), pega("shot", (3, 4, 5), 4)


def _planejar_drone(req_id, params, tl):
    from hypecut import drone_highlights as dh
    duration, shot = _params_drone(params)
    clipes = dh.ler_clipes(tl)
    if not clipes:
        raise RuntimeError("A timeline não tem clipes de vídeo")
    n_drone = sum(1 for c in clipes if c["drone"])
    total = len(clipes)

    def progresso(k, n, nome):
        _progress(req_id, "drone", 0.7 * (k - 1) / max(n, 1), f"Analisando {nome} ({k}/{n})")

    avisos = []
    cenas = dh.planejar(clipes, duration, shot, progresso=progresso, avisos=avisos)
    _progress(req_id, "drone", 0.7, "Análise pronta")
    resumo = {"clips": total, "drone_clips": n_drone, "scenes": len(cenas),
              "seconds": sum(c["dur_s"] for c in cenas)}
    if avisos:
        resumo["avisos"] = avisos
    return cenas, resumo


def _handle_drone_plan(req_id, params):
    try:
        _, tl = _timeline_atual(params, SUFIXOS_DRONE)
        _, resumo = _planejar_drone(req_id, params, tl)
        _respond(req_id, result={"timeline": tl.GetName(), **resumo})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_drone_apply(req_id, params):
    from hypecut import drone_highlights as dh
    from hypecut.finishing import applier
    try:
        proj, tl = _timeline_atual(params, SUFIXOS_DRONE)
        cenas, resumo = _planejar_drone(req_id, params, tl)
        look = bool(params.get("look"))
        if look:
            from powerfx import instalar
            instalar.instalar_luts()
            try:
                proj.RefreshLUTList()
            except Exception:
                pass
        _progress(req_id, "drone", 0.75, "Criando a cópia da timeline...")
        copia = applier.duplicate(tl, SUFIXO_HIGHLIGHTS)
        pool = proj.GetMediaPool()
        try:
            ok = proj.SetCurrentTimeline(copia)
            atual = proj.GetCurrentTimeline()
            if not ok or atual is None or atual.GetName() != copia.GetName():
                raise RuntimeError("Não consegui abrir a cópia; nada foi alterado na original.")
            _progress(req_id, "drone", 0.85, "Montando as cenas...")
            fps_tl = float(tl.GetSetting("timelineFrameRate") or 24)
            criados = dh.montar(copia, pool, cenas, fps_tl)
        except Exception as exc:
            try:
                pool.DeleteTimelines([copia])
                apagou = " A cópia incompleta foi apagada."
            except Exception:
                apagou = f" Apague a cópia '{copia.GetName()}' à mão."
            msg = str(exc)
            raise RuntimeError(msg + ("" if msg.endswith("original.") else apagou))
        r = {"failed": [], "look": None}
        if look:
            _progress(req_id, "drone", 0.95, "Aplicando o look Cinema Frio...")
            applier._aplicar_look(criados, dh.LOOK, "PowerCut", r)
        _progress(req_id, "drone", 1.0, "Highlights prontos")
        _respond(req_id, result={"timeline": tl.GetName(), "copy": copia.GetName(),
                                 "look": r["look"], "failed": r["failed"], **resumo})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


# ── Dispatch table ───────────────────────────────────────────────────
METHODS = {
    "ping": _handle_ping,
    "check_resolve": _handle_check_resolve,
    "list_bins": _handle_list_bins,
    "get_timeline_info": _handle_get_timeline_info,
    "analyze": _handle_analyze,
    "cancel_analysis": _handle_cancel_analysis,
    "finalize_choice": _handle_finalize_choice,
    "generate_captions": _handle_generate_captions,
    "preview_media_organization": _handle_preview_media_organization,
    "apply_media_organization": _handle_apply_media_organization,
    "finishing_plan": _handle_finishing_plan,
    "finishing_apply": _handle_finishing_apply,
    "drone_plan": _handle_drone_plan,
    "drone_apply": _handle_drone_apply,
}


# ── Main loop ────────────────────────────────────────────────────────

def main():
    sys.stderr.write("PowerCut bridge started\n")
    sys.stderr.flush()

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            _respond(None, error={"code": -32700, "message": "Parse error"})
            continue

        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params", {})

        handler = METHODS.get(method)
        if handler is None:
            _respond(req_id, error={"code": -32601, "message": f"Method '{method}' not found"})
            continue

        try:
            handler(req_id, params)
        except Exception as exc:
            _respond(req_id, error={"code": -1, "message": str(exc), "trace": traceback.format_exc()})

    sys.stderr.write("PowerCut bridge stopped\n")


if __name__ == "__main__":
    main()
