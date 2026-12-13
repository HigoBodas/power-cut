import math
import os
import subprocess
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import tkinter.filedialog as filedialog
from pathlib import Path

import cv2
import customtkinter as ctk
from PIL import Image as PILImage
from PIL import ImageTk

from hypecut import resolve_connector as rc
from hypecut.beat_detection import detect_beats
from hypecut.scoring import frame_metrics
from hypecut.scene_detector import detect_scenes
from hypecut.scoring.base import ScoredSegment, is_drone_clip
from hypecut.scoring.engine_a import EngineA
from hypecut.scoring.engine_b import EngineB
from hypecut.scoring.engine_c import EngineC
from hypecut.selector import generate_options, CutOption, score_to_band
from hypecut.energy_matching import compute_intensity_windows, match_segments_to_windows
from hypecut.timeline_builder import build_candidate_timelines, finalize_choice
from hypecut.gui.screens.tasks import TasksScreenMixin
from hypecut.gui.screens.wizard_scope import WizardScopeMixin
from hypecut.gui.screens.cards import CardsMixin
from hypecut.gui.screens.captions import CaptionsScreenMixin
from hypecut.gui.presets import PRESET_KEYS, preset_weights_for_engine_a

# Canonical (language-independent) keys — never shown to the user directly,
# used to look up the real engine/duration behind whatever label is
# currently displayed in the selected language.
ENGINE_KEYS = ["A", "B", "C"]
ENGINE_CLASSES = {"A": EngineA, "B": EngineB, "C": EngineC}

DURATION_KEYS = ["short", "medium", "ready"]
DURATION_RANGES = {
    "short": (15.0, 30.0),
    "medium": (30.0, 45.0),
    "ready": (45.0, 90.0),
}

# Progress panel shown during analysis: each pipeline stage owns a slice of
# the overall 0-1 bar, so per-clip progress inside "scoring" (the slow part)
# still reads as smooth incremental movement rather than a jump per stage.
PROGRESS_STAGE_KEYS = ["fetch", "scoring", "options", "timelines"]
PROGRESS_STAGE_BOUNDS = {
    "fetch": (0.0, 0.05),
    "scoring": (0.05, 0.75),
    "options": (0.75, 0.85),
    "timelines": (0.85, 1.0),
}

LANGUAGE_KEYS = ["pt", "en", "es"]
LANGUAGE_LABELS = {"pt": "🇧🇷 PT", "en": "🇺🇸 EN", "es": "🇪🇸 ES"}

COLOR_BAND_HEX = {
    "azul": "#0643b1",
    "amarelo": "#f5a623",
    "branco": "#f5f5f5",
    "vermelho": "#c62828",
}

COLOR_BAND_TEXT = {
    "azul": "#ffffff",
    "amarelo": "#292929",
    "branco": "#292929",
    "vermelho": "#ffffff",
}

BRAND_BLUE = "#0643b1"
BRAND_BLUE_LIGHT = "#5ec6ff"
BRAND_BG = "#141414"
BRAND_GRAPHITE = "#292929"
BRAND_GRAPHITE_DARK = "#1f1f1f"
BRAND_WHITE = "#f5f5f5"
BRAND_GREEN = "#2e7d32"
BRAND_RED = "#c62828"
# Low-contrast hairline used for structural panel edges (header, cards) —
# an Apple-style "flat glass" cue: neutral edge definition instead of a
# shadow, kept separate from BRAND_BLUE so blue stays reserved for
# interactive/selected state.
BRAND_SEPARATOR = "#3a3a3c"
# Yellow-green "attention" accent (DaVinci Resolve-style highlight), used for
# the status box border while HypeCut is waiting for a Resolve connection.
BRAND_ATTENTION = "#c7d93e"

HEADING_FONT_FAMILY = "Gilroy-Bold"
SUBTITLE_FONT_FAMILY = "Montserrat"

APP_VERSION = "0.1.0"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ICON_BADGE_PATH = Path(__file__).resolve().parent / "assets" / "icon_circle.png"

# state -> (button background, button text color)
UPDATE_STATE_COLORS = {
    "idle": (BRAND_GRAPHITE_DARK, BRAND_WHITE),
    "checking": (BRAND_GRAPHITE_DARK, BRAND_WHITE),
    "available": (BRAND_BLUE, BRAND_WHITE),
    "updated": (BRAND_GREEN, BRAND_WHITE),
    "downloading": (BRAND_GRAPHITE, BRAND_RED),
}

STRINGS = {
    "pt": {
        "app_subtitle": "Corte viral por análise de vídeo",
        "status_waiting": "AGUARDANDO O DAVINCI RESOLVE...",
        "status_connected": "Conectado — projeto \"{name}\"",
        "update_idle": "Buscar atualização",
        "update_checking": "Verificando...",
        "update_available": "Atualização disponível",
        "update_downloading": "Baixando atualização...",
        "update_updated": "Atualizado",
        "update_updated_restart": "Atualizado — reinicie o HypeCut",
        "update_apply_failed": "Falha ao atualizar: {error}",
        "engine_A": "Motor A — Leve",
        "engine_B": "Motor B — Preciso",
        "engine_C": "Motor C — Avançado",
        "duration_short": "Curto (15–30s)",
        "duration_medium": "Médio (30–45s)",
        "duration_ready": "Pronto pra postar (45s–1min30)",
        "duration_short_desc": "Cenas rápidas para entradas e introduções de vídeos dopaminérgicos.",
        "duration_medium_desc": "Um corte conceitual, com respiro entre as cenas.",
        "duration_ready_desc": "Já sai pronto pra postar, sem precisar cortar mais nada.",
        "engine_A_desc": "Rápido: prioriza nitidez, movimento e presença de rosto.",
        "engine_B_desc": "Detecção de rosto mais precisa (MediaPipe), ideal quando há pessoas em quase toda cena.",
        "engine_C_desc": "Mais lento: soma composição (regra dos terços) e estabilidade ao critério do Motor B.",
        "engine_A_detail": "Analisa nitidez da imagem, quanto a cena se move e se há um rosto visível, com pesos fixos de 30%/40%/30%. É o motor mais rápido porque não usa detecção de rosto por IA, só um classificador clássico (Haar), então roda bem em qualquer clipe.",
        "engine_B_detail": "Usa o MediaPipe (a mesma tecnologia de detecção facial do Google) pra achar rostos com muito mais precisão que o Motor A. Roda um pouco mais devagar, mas erra bem menos em cenas com pessoas.",
        "engine_C_detail": "Pega tudo que o Motor B já calcula e soma dois critérios extras: se o rosto está bem posicionado na composição (regra dos terços) e se a câmera está estável. É o motor mais completo, mas também o mais lento dos três.",
        "preset_standard_detail": "Não muda nada — usa os pesos originais de cada motor, exatamente como se nenhuma predefinição tivesse sido escolhida.",
        "preset_funny_detail": "No Motor A, aumenta bastante o peso dado à presença de rosto (60%) e reduz nitidez/movimento — pensado pra cortes de reação, risada e expressão facial forte.",
        "preset_educational_detail": "No Motor A, prioriza nitidez (50%) e reduz movimento (10%) — pensado pra planos mais parados, tipo explicação de produto ou demonstração de detalhe.",
        "preset_political_detail": "No Motor A, prioriza ainda mais nitidez (60%) e quase elimina o peso de movimento — pensado pra planos formais, com a pessoa falando parada no centro do quadro.",
        "preset_emotional_detail": "No Motor A, equilibra rosto (50%) e movimento (30%) — pensado pra depoimentos e momentos emotivos, onde tanto a expressão quanto o gesto importam.",
        "source_timeline": "Timeline atual",
        "source_label": "Fonte dos clipes",
        "engine_label": "Motor de análise",
        "duration_label": "Duração alvo",
        "analyze": "Gerar HypeCut Viral",
        "analyzing": "Analisando...",
        "choose": "Escolher",
        "not_recommended": "⚠️ não recomendado",
        "points": "pontos",
        "final_name_prompt": "Nome final da timeline:",
        "timeline_ready": "Timeline '{name}' pronta no seu projeto.",
        "already_created": "✓ Timeline criada",
        "no_valid_clips": "Nenhum clipe de vídeo válido encontrado nessa fonte.",
        "some_clips_skipped": "Alguns clipes não puderam ser analisados e foram ignorados: {names}",
        "no_strong_cut": "O material bruto não rendeu um corte forte — nenhuma opção passou de 70 pontos.",
        "unexpected_error": "Erro inesperado: {error}",
        "no_current_timeline": "Nenhuma timeline ativa no projeto.",
        "stage_fetch": "Buscando clipes",
        "stage_scoring": "Detectando cenas e pontuando clipes",
        "stage_options": "Selecionando os melhores cortes",
        "stage_timelines": "Montando as opções no Resolve",
        "progress_status_fetch": "Buscando clipes na fonte selecionada...",
        "progress_status_scoring": "Analisando clipe {current}/{total}: {name}",
        "progress_status_options": "Selecionando os melhores cortes...",
        "progress_status_timelines": "Montando as opções na timeline...",
        "time_saved_label": "Tempo bruto economizado até agora: {value}",
        "cancel_analysis": "Cancelar análise",
        "cancelling": "Encerrando...",
        "analysis_cancelled": "Análise cancelada. Os clipes já analisados não foram usados — nenhuma opção foi gerada.",
        "home_tasks_title": "Escolha a sua próxima tarefa",
        "home_tasks_subtitle": "Cada tarefa já sabe o que fazer — escolha uma pra começar.",
        "task_generate_reels_title": "Gerar Reels virais",
        "task_generate_reels_desc": "Corta os melhores momentos dos seus clipes brutos em opções prontas pra postar, só analisando a imagem.",
        "task_badge_new": "novo",
        "task_badge_soon": "em breve",
        "nav_back": "← Voltar",
        "task_captions_title": "Gerar legendas automáticas",
        "task_captions_desc": "Transcreve o áudio com IA (Groq Whisper via OmniRoute) e gera um arquivo .srt pronto pra importar no Resolve.",
        "captions_choose_file": "Escolher arquivo de áudio/vídeo",
        "captions_generating": "Transcrevendo e gerando legenda...",
        "captions_done_title": "Legenda pronta",
        "captions_done_msg": "Legenda salva em:\n{path}\n\n{imported}",
        "captions_imported_yes": "Também foi adicionada à Media Pool do Resolve — arraste pra timeline pra usar.",
        "captions_imported_no": "Não deu pra confirmar a importação automática. Importe manualmente: Media Pool → botão direito → Import Media.",
        "captions_error_title": "Erro ao gerar legenda",
        "task_best_takes_title": "Selecionar as melhores tomadas",
        "task_best_takes_desc": "Compara tomadas repetidas do mesmo plano e aponta a mais nítida e estável.",
        "task_drone_highlights_title": "Destacar cenas de drone",
        "task_drone_highlights_desc": "Encontra os trechos mais estáveis e bonitos das filmagens aéreas.",
        "wizard_step_scope": "1 Escopo",
        "wizard_step_review": "2 Revisão",
        "scope_title": "Definir escopo",
        "scope_subtitle": "Escolha quais clipes o HypeCut vai analisar.",
        "scope_whole_timeline": "Toda a linha do tempo",
        "scope_in_out": "Pontos de entrada/saída",
        "scope_in_out_soon_note": "Em breve — por enquanto o HypeCut sempre analisa a timeline inteira.",
        "scope_tracks_title": "Trilhas da timeline atual",
        "scope_tracks_placeholder": "Conecte o DaVinci Resolve pra ver as trilhas aqui.",
        "scope_validate_button": "Validar escopo",
        "preset_label": "Predefinição de ajuste fino",
        "preset_standard": "Padrão",
        "preset_standard_desc": "Pesos originais de cada motor, sem ajuste.",
        "preset_funny": "Humorístico",
        "preset_funny_desc": "Prioriza rostos e expressão — bom pra cortes de reação e piada.",
        "preset_educational": "Educativo",
        "preset_educational_desc": "Prioriza nitidez e planos parados — bom pra detalhe e explicação.",
        "preset_political": "Político",
        "preset_political_desc": "Prioriza estabilidade e enquadramento formal — bom pra fala ao centro.",
        "preset_emotional": "Emocional",
        "preset_emotional_desc": "Equilíbrio entre rosto e movimento — bom pra depoimentos.",
        "preset_weights_unsupported_note": "Esta predefinição só ajusta o Motor A por enquanto — com outro motor selecionado, ela não muda a pontuação.",
        "fine_tune_label": "Ajuste fino (opcional)",
        "fine_tune_placeholder": "Descreva em texto livre o que você quer priorizar neste corte...",
        "fine_tune_not_yet_applied_note": "Este texto ainda não influencia a seleção — por enquanto ele só aparece aqui como anotação. Em breve vamos conectar isso ao motor de análise.",
        "fine_tune_description_prefix": "Será criada uma nova timeline com os melhores cortes de",
        "review_recap_title": "Revisão",
        "review_recap_scope_whole": "Toda a timeline",
        "review_recap_scope_in_out": "Pontos de entrada/saída (em breve — usando a timeline inteira)",
        "music_sync_label": "Sincronizar com música (opcional)",
        "music_sync_choose": "Escolher música",
        "music_sync_none": "Nenhuma música selecionada",
        "music_sync_detecting": "Detectando batida...",
        "music_sync_detected": "{bpm} BPM detectado — {name}",
        "music_sync_failed": "Não consegui detectar a batida: {error}",
        "option_music_synced": "Opção Ritmo — sincronizada com a música",
    },
    "en": {
        "app_subtitle": "Viral cuts from video analysis",
        "status_waiting": "WAITING FOR DAVINCI RESOLVE...",
        "status_connected": "Connected — project \"{name}\"",
        "update_idle": "Check for updates",
        "update_checking": "Checking...",
        "update_available": "Update available",
        "update_downloading": "Downloading update...",
        "update_updated": "Up to date",
        "update_updated_restart": "Updated — restart HypeCut",
        "update_apply_failed": "Update failed: {error}",
        "engine_A": "Engine A — Light",
        "engine_B": "Engine B — Precise",
        "engine_C": "Engine C — Advanced",
        "duration_short": "Short (15–30s)",
        "duration_medium": "Medium (30–45s)",
        "duration_ready": "Ready to post (45s–1min30)",
        "duration_short_desc": "Fast-paced scenes for intros and openers of high-energy videos.",
        "duration_medium_desc": "A conceptual cut, with breathing room between scenes.",
        "duration_ready_desc": "Comes out ready to post, no further trimming needed.",
        "engine_A_desc": "Fast: prioritizes sharpness, motion and face presence.",
        "engine_B_desc": "More precise face detection (MediaPipe), best when people are on screen most of the time.",
        "engine_C_desc": "Slower: adds composition (rule of thirds) and stability on top of Engine B's criteria.",
        "engine_A_detail": "Looks at image sharpness, how much the scene moves, and whether a face is visible, with fixed 30%/40%/30% weights. It's the fastest engine because it doesn't use AI-based face detection, just a classic (Haar) classifier, so it runs well on any clip.",
        "engine_B_detail": "Uses MediaPipe (the same face-detection tech Google ships) to find faces far more accurately than Engine A. Runs a bit slower, but misses much less in scenes with people.",
        "engine_C_detail": "Takes everything Engine B already computes and adds two extra criteria: whether the face is well placed in the composition (rule of thirds) and whether the camera is steady. It's the most complete of the three, but also the slowest.",
        "preset_standard_detail": "Changes nothing — uses each engine's original weights, exactly as if no preset had been picked.",
        "preset_funny_detail": "On Engine A, heavily raises the weight given to face presence (60%) and lowers sharpness/motion — built for reaction, laughter, and strong-expression cuts.",
        "preset_educational_detail": "On Engine A, prioritizes sharpness (50%) and lowers motion (10%) — built for steadier shots, like product explanations or detail demos.",
        "preset_political_detail": "On Engine A, prioritizes sharpness even more (60%) and nearly zeroes out motion — built for formal shots, with the person speaking steady at the center of frame.",
        "preset_emotional_detail": "On Engine A, balances face (50%) and motion (30%) — built for testimonials and emotional moments, where both expression and gesture matter.",
        "source_timeline": "Current timeline",
        "source_label": "Clip source",
        "engine_label": "Analysis engine",
        "duration_label": "Target duration",
        "analyze": "Generate HypeCut Viral",
        "analyzing": "Analyzing...",
        "choose": "Choose",
        "not_recommended": "⚠️ not recommended",
        "points": "points",
        "final_name_prompt": "Final timeline name:",
        "timeline_ready": "Timeline '{name}' is ready in your project.",
        "already_created": "✓ Timeline created",
        "no_valid_clips": "No valid video clips found in that source.",
        "some_clips_skipped": "Some clips couldn't be analyzed and were skipped: {names}",
        "no_strong_cut": "The raw footage didn't yield a strong cut — no option scored above 70 points.",
        "unexpected_error": "Unexpected error: {error}",
        "no_current_timeline": "No active timeline in the project.",
        "stage_fetch": "Fetching clips",
        "stage_scoring": "Detecting scenes and scoring clips",
        "stage_options": "Selecting the best cuts",
        "stage_timelines": "Building the options in Resolve",
        "progress_status_fetch": "Fetching clips from the selected source...",
        "progress_status_scoring": "Analyzing clip {current}/{total}: {name}",
        "progress_status_options": "Selecting the best cuts...",
        "progress_status_timelines": "Building the options in the timeline...",
        "time_saved_label": "Raw work time saved so far: {value}",
        "cancel_analysis": "Cancel analysis",
        "cancelling": "Stopping...",
        "analysis_cancelled": "Analysis cancelled. Already-analyzed clips weren't used — no option was generated.",
        "home_tasks_title": "Choose your next task",
        "home_tasks_subtitle": "Each task already knows what to do — pick one to start.",
        "task_generate_reels_title": "Generate viral Reels",
        "task_generate_reels_desc": "Cuts the best moments from your raw clips into ready-to-post options, using only the image.",
        "task_badge_new": "new",
        "task_badge_soon": "coming soon",
        "nav_back": "← Back",
        "task_captions_title": "Generate automatic captions",
        "task_captions_desc": "Transcribes the audio with AI (Groq Whisper via OmniRoute) and produces an .srt file ready to import into Resolve.",
        "captions_choose_file": "Choose audio/video file",
        "captions_generating": "Transcribing and generating caption...",
        "captions_done_title": "Caption ready",
        "captions_done_msg": "Caption saved to:\n{path}\n\n{imported}",
        "captions_imported_yes": "Also added to Resolve's Media Pool — drag it onto the timeline to use it.",
        "captions_imported_no": "Couldn't confirm automatic import. Import manually: Media Pool → right-click → Import Media.",
        "captions_error_title": "Error generating caption",
        "task_best_takes_title": "Pick the best takes",
        "task_best_takes_desc": "Compares repeated takes of the same shot and points out the sharpest, steadiest one.",
        "task_drone_highlights_title": "Highlight drone shots",
        "task_drone_highlights_desc": "Finds the steadiest, best-looking sections of your aerial footage.",
        "wizard_step_scope": "1 Scope",
        "wizard_step_review": "2 Review",
        "scope_title": "Set the scope",
        "scope_subtitle": "Choose which clips HypeCut will analyze.",
        "scope_whole_timeline": "Whole timeline",
        "scope_in_out": "In/out points",
        "scope_in_out_soon_note": "Coming soon — for now HypeCut always analyzes the whole timeline.",
        "scope_tracks_title": "Current timeline tracks",
        "scope_tracks_placeholder": "Connect DaVinci Resolve to see the tracks here.",
        "scope_validate_button": "Validate scope",
        "preset_label": "Fine-tune preset",
        "preset_standard": "Standard",
        "preset_standard_desc": "Each engine's original weights, unchanged.",
        "preset_funny": "Funny",
        "preset_funny_desc": "Prioritizes faces and expression — good for reaction/joke cuts.",
        "preset_educational": "Educational",
        "preset_educational_desc": "Prioritizes sharpness and static shots — good for detail and explanation.",
        "preset_political": "Political",
        "preset_political_desc": "Prioritizes stability and formal framing — good for centered talking shots.",
        "preset_emotional": "Emotional",
        "preset_emotional_desc": "Balances face and motion — good for testimonials.",
        "preset_weights_unsupported_note": "This preset only adjusts Engine A for now — with another engine selected, it doesn't change scoring.",
        "fine_tune_label": "Fine-tune (optional)",
        "fine_tune_placeholder": "Describe in free text what you want this cut to prioritize...",
        "fine_tune_not_yet_applied_note": "This text doesn't affect the selection yet — for now it's just a note. We'll wire it into the analysis engine soon.",
        "fine_tune_description_prefix": "A new timeline will be created with the best cuts of",
        "review_recap_title": "Review",
        "review_recap_scope_whole": "Whole timeline",
        "review_recap_scope_in_out": "In/out points (coming soon — using the whole timeline)",
        "music_sync_label": "Sync to music (optional)",
        "music_sync_choose": "Choose music",
        "music_sync_none": "No music selected",
        "music_sync_detecting": "Detecting beat...",
        "music_sync_detected": "{bpm} BPM detected — {name}",
        "music_sync_failed": "Couldn't detect the beat: {error}",
        "option_music_synced": "Rhythm Option — synced to the music",
    },
    "es": {
        "app_subtitle": "Corte viral por análisis de video",
        "status_waiting": "ESPERANDO A DAVINCI RESOLVE...",
        "status_connected": "Conectado — proyecto \"{name}\"",
        "update_idle": "Buscar actualización",
        "update_checking": "Comprobando...",
        "update_available": "Actualización disponible",
        "update_downloading": "Descargando actualización...",
        "update_updated": "Actualizado",
        "update_updated_restart": "Actualizado — reinicia HypeCut",
        "update_apply_failed": "Error al actualizar: {error}",
        "engine_A": "Motor A — Ligero",
        "engine_B": "Motor B — Preciso",
        "engine_C": "Motor C — Avanzado",
        "duration_short": "Corto (15–30s)",
        "duration_medium": "Medio (30–45s)",
        "duration_ready": "Listo para publicar (45s–1min30)",
        "duration_short_desc": "Escenas rápidas para intros y aperturas de videos con mucha energía.",
        "duration_medium_desc": "Un corte conceptual, con respiro entre escenas.",
        "duration_ready_desc": "Sale listo para publicar, sin necesitar más recortes.",
        "engine_A_desc": "Rápido: prioriza nitidez, movimiento y presencia de rostro.",
        "engine_B_desc": "Detección de rostro más precisa (MediaPipe), ideal cuando hay personas en casi toda la escena.",
        "engine_C_desc": "Más lento: suma composición (regla de los tercios) y estabilidad al criterio del Motor B.",
        "engine_A_detail": "Analiza la nitidez de la imagen, cuánto se mueve la escena y si hay un rostro visible, con pesos fijos de 30%/40%/30%. Es el motor más rápido porque no usa detección facial por IA, solo un clasificador clásico (Haar), así que funciona bien en cualquier clip.",
        "engine_B_detail": "Usa MediaPipe (la misma tecnología de detección facial de Google) para encontrar rostros con mucha más precisión que el Motor A. Es un poco más lento, pero falla mucho menos en escenas con personas.",
        "engine_C_detail": "Toma todo lo que ya calcula el Motor B y suma dos criterios extra: si el rostro está bien ubicado en la composición (regla de los tercios) y si la cámara está estable. Es el motor más completo, pero también el más lento de los tres.",
        "preset_standard_detail": "No cambia nada — usa los pesos originales de cada motor, exactamente como si no se hubiera elegido ninguna predefinición.",
        "preset_funny_detail": "En el Motor A, aumenta bastante el peso dado a la presencia de rostro (60%) y reduce nitidez/movimiento — pensado para cortes de reacción, risa y expresión facial fuerte.",
        "preset_educational_detail": "En el Motor A, prioriza nitidez (50%) y reduce movimiento (10%) — pensado para planos más fijos, como explicación de producto o demostración de detalle.",
        "preset_political_detail": "En el Motor A, prioriza aún más la nitidez (60%) y casi elimina el peso del movimiento — pensado para planos formales, con la persona hablando fija en el centro del cuadro.",
        "preset_emotional_detail": "En el Motor A, equilibra rostro (50%) y movimiento (30%) — pensado para testimonios y momentos emotivos, donde importan tanto la expresión como el gesto.",
        "source_timeline": "Línea de tiempo actual",
        "source_label": "Fuente de los clips",
        "engine_label": "Motor de análisis",
        "duration_label": "Duración objetivo",
        "analyze": "Generar HypeCut Viral",
        "analyzing": "Analizando...",
        "choose": "Elegir",
        "not_recommended": "⚠️ no recomendado",
        "points": "puntos",
        "final_name_prompt": "Nombre final de la línea de tiempo:",
        "timeline_ready": "La línea de tiempo '{name}' está lista en tu proyecto.",
        "already_created": "✓ Línea de tiempo creada",
        "no_valid_clips": "No se encontraron clips de video válidos en esa fuente.",
        "some_clips_skipped": "Algunos clips no se pudieron analizar y fueron omitidos: {names}",
        "no_strong_cut": "El material bruto no generó un corte fuerte — ninguna opción superó los 70 puntos.",
        "unexpected_error": "Error inesperado: {error}",
        "no_current_timeline": "No hay una línea de tiempo activa en el proyecto.",
        "stage_fetch": "Buscando clips",
        "stage_scoring": "Detectando escenas y puntuando clips",
        "stage_options": "Seleccionando los mejores cortes",
        "stage_timelines": "Montando las opciones en Resolve",
        "progress_status_fetch": "Buscando clips en la fuente seleccionada...",
        "progress_status_scoring": "Analizando clip {current}/{total}: {name}",
        "progress_status_options": "Seleccionando los mejores cortes...",
        "progress_status_timelines": "Montando las opciones en la línea de tiempo...",
        "time_saved_label": "Tiempo bruto ahorrado hasta ahora: {value}",
        "cancel_analysis": "Cancelar análisis",
        "cancelling": "Deteniendo...",
        "analysis_cancelled": "Análisis cancelado. Los clips ya analizados no se usaron — no se generó ninguna opción.",
        "home_tasks_title": "Elige tu próxima tarea",
        "home_tasks_subtitle": "Cada tarea ya sabe qué hacer — elige una para empezar.",
        "task_generate_reels_title": "Generar Reels virales",
        "task_generate_reels_desc": "Corta los mejores momentos de tus clips en bruto en opciones listas para publicar, analizando solo la imagen.",
        "task_badge_new": "nuevo",
        "task_badge_soon": "próximamente",
        "nav_back": "← Volver",
        "task_captions_title": "Generar subtítulos automáticos",
        "task_captions_desc": "Transcribe el audio con IA (Groq Whisper vía OmniRoute) y genera un archivo .srt listo para importar en Resolve.",
        "captions_choose_file": "Elegir archivo de audio/video",
        "captions_generating": "Transcribiendo y generando subtítulo...",
        "captions_done_title": "Subtítulo listo",
        "captions_done_msg": "Subtítulo guardado en:\n{path}\n\n{imported}",
        "captions_imported_yes": "También se añadió a la Media Pool de Resolve — arrástralo a la línea de tiempo para usarlo.",
        "captions_imported_no": "No se pudo confirmar la importación automática. Importa manualmente: Media Pool → clic derecho → Import Media.",
        "captions_error_title": "Error al generar el subtítulo",
        "task_best_takes_title": "Seleccionar las mejores tomas",
        "task_best_takes_desc": "Compara tomas repetidas del mismo plano y señala la más nítida y estable.",
        "task_drone_highlights_title": "Destacar escenas de dron",
        "task_drone_highlights_desc": "Encuentra los tramos más estables y bonitos de tus grabaciones aéreas.",
        "wizard_step_scope": "1 Alcance",
        "wizard_step_review": "2 Revisión",
        "scope_title": "Definir el alcance",
        "scope_subtitle": "Elige qué clips va a analizar el HypeCut.",
        "scope_whole_timeline": "Toda la línea de tiempo",
        "scope_in_out": "Puntos de entrada/salida",
        "scope_in_out_soon_note": "Próximamente — por ahora el HypeCut siempre analiza toda la línea de tiempo.",
        "scope_tracks_title": "Pistas de la línea de tiempo actual",
        "scope_tracks_placeholder": "Conecta DaVinci Resolve para ver las pistas aquí.",
        "scope_validate_button": "Validar alcance",
        "preset_label": "Predefinición de ajuste fino",
        "preset_standard": "Estándar",
        "preset_standard_desc": "Pesos originales de cada motor, sin ajuste.",
        "preset_funny": "Humorístico",
        "preset_funny_desc": "Prioriza rostros y expresión — bueno para cortes de reacción o chiste.",
        "preset_educational": "Educativo",
        "preset_educational_desc": "Prioriza nitidez y planos fijos — bueno para detalle y explicación.",
        "preset_political": "Político",
        "preset_political_desc": "Prioriza estabilidad y encuadre formal — bueno para hablar al centro.",
        "preset_emotional": "Emocional",
        "preset_emotional_desc": "Equilibrio entre rostro y movimiento — bueno para testimonios.",
        "preset_weights_unsupported_note": "Esta predefinición solo ajusta el Motor A por ahora — con otro motor seleccionado, no cambia la puntuación.",
        "fine_tune_label": "Ajuste fino (opcional)",
        "fine_tune_placeholder": "Describe en texto libre qué quieres priorizar en este corte...",
        "fine_tune_not_yet_applied_note": "Este texto todavía no influye en la selección — por ahora solo aparece aquí como anotación. Pronto lo conectaremos al motor de análisis.",
        "fine_tune_description_prefix": "Se creará una nueva línea de tiempo con los mejores cortes de",
        "review_recap_title": "Revisión",
        "review_recap_scope_whole": "Toda la línea de tiempo",
        "review_recap_scope_in_out": "Puntos de entrada/salida (próximamente — usando toda la línea de tiempo)",
        "music_sync_label": "Sincronizar con música (opcional)",
        "music_sync_choose": "Elegir música",
        "music_sync_none": "Ninguna música seleccionada",
        "music_sync_detecting": "Detectando el ritmo...",
        "music_sync_detected": "{bpm} BPM detectado — {name}",
        "music_sync_failed": "No pude detectar el ritmo: {error}",
        "option_music_synced": "Opción Ritmo — sincronizada con la música",
    },
}


class _FakeDurationMenu:
    """Duck-types CTkOptionMenu's `cget("values")` for the cards-based
    duration picker, so existing tests asserting on the available labels
    don't need to know cards replaced a dropdown."""

    def __init__(self, app: "HypeCutApp"):
        self._app = app

    def cget(self, key):
        assert key == "values"
        return [self._app._t(f"duration_{k}") for k in DURATION_KEYS]


class _FakeEngineMenu:
    def __init__(self, app: "HypeCutApp"):
        self._app = app

    def cget(self, key):
        assert key == "values"
        return [self._app._t(f"engine_{k}") for k in ENGINE_KEYS]


class HypeCutApp(TasksScreenMixin, WizardScopeMixin, CardsMixin, CaptionsScreenMixin, ctk.CTk):
    def __init__(self):
        super().__init__()
        self._cancel_requested = threading.Event()
        self.lang = "pt"
        self.title("HypeCut")
        self.geometry("600x700")
        self.configure(fg_color=BRAND_BG)
        # Keep HypeCut floating above the DaVinci Resolve window by default —
        # the whole point is to glance at it while working in Resolve without
        # alt-tabbing, especially on a single-monitor setup. Toggleable via
        # the pin button in the header (_toggle_always_on_top), for anyone
        # who wants it to behave like a normal window instead.
        self._always_on_top = True
        self.attributes("-topmost", self._always_on_top)

        # Best-effort: sets the window/Dock icon when Tk's Cocoa backend
        # supports it. When this process runs via the Python.framework's own
        # launcher (see scripts/build_macos_app.sh), macOS still shows that
        # shared Python.app icon on the Dock tile and in native alert
        # dialogs — fixing that fully needs a real bundled build (py2app/
        # PyInstaller), which is future packaging work, not a code fix here.
        self._icon_image_ref = ImageTk.PhotoImage(PILImage.open(ICON_BADGE_PATH))
        try:
            self.iconphoto(True, self._icon_image_ref)
        except Exception:
            pass

        self._project = None
        self._current_timeline_name: str | None = None
        self._candidates: list[tuple[str, object]] = []
        self._engine_key = "A"
        self._duration_key = "short"
        self._preset_key = "standard"
        self._fine_tune_text = ""
        self._update_state = "idle"

        self._label_font = ctk.CTkFont(size=13, weight="bold")
        self._heading_font = ctk.CTkFont(size=15, weight="bold")

        self._build_header()
        self._build_status_box()

        # Footer: small secondary update-check button above the version
        # line, both centered together near the bottom edge — deliberately
        # not a prominent full-width control.
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", pady=(18, 8))
        self._build_update_controls(footer)
        self._version_label = ctk.CTkLabel(
            footer, text=f"HypeCut v{APP_VERSION}", text_color="#5a5f66", font=ctk.CTkFont(size=11)
        )
        self._version_label.pack(pady=(4, 0))
        ctk.CTkLabel(
            footer,
            text="desenvolvido — Higo Bodas",
            text_color=BRAND_BLUE,
            font=ctk.CTkFont(size=10, slant="italic"),
        ).pack(pady=(2, 0))

        self._main_area = ctk.CTkFrame(self, fg_color="transparent")
        self._main_area.pack(fill="both", expand=True, padx=20, pady=(14, 0))
        self._main_area.grid_rowconfigure(0, weight=1)
        self._main_area.grid_columnconfigure(0, weight=1)

        # Tela de revisão = só o formulário de configuração (fonte, motor,
        # duração, preset, ajuste fino, música + botão Analisar). Progresso
        # e resultado moraram aqui dentro por um tempo, empilhados embaixo
        # do formulário — mas isso deixava tudo "junto" na mesma tela. Agora
        # cada etapa do fluxo (config → progresso → resultado) é uma tela
        # própria, trocada via _raise_screen(), igual Home/Wizard/Captions.
        self._review_screen_frame = ctk.CTkFrame(self._main_area, fg_color="transparent")

        self._controls_card = ctk.CTkScrollableFrame(
            self._review_screen_frame, fg_color=BRAND_GRAPHITE, scrollbar_button_color=BRAND_BLUE,
            corner_radius=20, border_width=1, border_color=BRAND_SEPARATOR,
        )
        self._review_step_header_labels = self._build_step_header(
            self._controls_card, active_step=2, on_back=self._show_wizard_scope
        )
        self._recap_label = ctk.CTkLabel(
            self._controls_card, text="", text_color="#8a8f98", font=ctk.CTkFont(size=11), justify="left"
        )
        self._recap_label.pack(anchor="w", padx=16, pady=(8, 0))
        self._build_source_controls(self._controls_card)
        self._build_engine_controls(self._controls_card)
        self._build_duration_controls(self._controls_card)
        self._build_preset_controls(self._controls_card)
        self._build_fine_tune_controls(self._controls_card)
        self._build_action_controls(self._controls_card)
        self._controls_card.pack(fill="both", expand=True)

        # Tela de processo = progresso da análise (enquanto roda) e, em
        # seguida, a escolha do corte gerado — dois momentos que nunca
        # aparecem ao mesmo tempo, então reaproveitam o mesmo container
        # (_build_progress_view / _show_results destroem e reconstroem o
        # conteúdo dele a cada chamada), mas como tela própria, isolada do
        # formulário de configuração.
        self._process_screen_frame = ctk.CTkFrame(self._main_area, fg_color="transparent")

        self._results_frame = ctk.CTkScrollableFrame(
            self._process_screen_frame, fg_color=BRAND_GRAPHITE, scrollbar_button_color=BRAND_BLUE,
            corner_radius=20, border_width=1, border_color=BRAND_SEPARATOR,
        )
        self._results_frame.pack(fill="both", expand=True)

        self._build_home_tasks_screen()
        self._build_wizard_scope_screen()
        self._build_captions_screen()

        # As 5 telas ocupam a MESMA célula do grid, uma de cada vez —
        # _raise_screen() faz grid_remove() nas outras e grid() na visível.
        # Isso evita uma falha real e reproduzível do CustomTkinter: alternar
        # telas via pack/pack_forget em sucessão rápida (o botão "Voltar"
        # expôs isso) deixava CTkLabel específicas sem redesenhar — o texto
        # simplesmente sumia, mesmo com os frames/botões vizinhos intactos.
        self._show_home_tasks()

        threading.Thread(target=self._wait_for_resolve, daemon=True).start()

    def _t(self, key: str, **kwargs) -> str:
        text = STRINGS[self.lang][key]
        return text.format(**kwargs) if kwargs else text

    def _show_alert(self, kind: str, message: str) -> None:
        """Dialogo com a cara da marca (fundo grafite, badge com detalhes
        coloridos), no lugar do alerta nativo do sistema — que aparecia
        com o icone generico do Python, nao o do HypeCut. kind e um de
        "info" / "warning" / "error", so muda a cor do anel ao redor do
        badge. Precisa ser chamado da thread principal (via self.after
        quando disparado de uma thread de fundo)."""
        accent = {"info": BRAND_BLUE_LIGHT, "warning": BRAND_ATTENTION, "error": BRAND_RED}.get(kind, BRAND_BLUE_LIGHT)

        dialog = ctk.CTkToplevel(self)
        dialog.title("HypeCut")
        dialog.configure(fg_color=BRAND_GRAPHITE)
        dialog.resizable(False, False)
        dialog.transient(self)

        badge_frame = ctk.CTkFrame(
            dialog, fg_color=BRAND_GRAPHITE_DARK, corner_radius=32,
            width=64, height=64, border_width=2, border_color=accent,
        )
        badge_frame.pack(pady=(28, 14))
        badge_frame.pack_propagate(False)
        dialog._badge_image_ref = ctk.CTkImage(
            light_image=PILImage.open(ICON_BADGE_PATH), dark_image=PILImage.open(ICON_BADGE_PATH), size=(40, 40)
        )
        badge_label = ctk.CTkLabel(badge_frame, image=dialog._badge_image_ref, text="")
        badge_label.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            dialog, text=message, text_color=BRAND_WHITE, font=self._label_font,
            wraplength=320, justify="center",
        ).pack(padx=28, pady=(0, 22))

        ok_button = ctk.CTkButton(
            dialog, text="OK", width=110, fg_color=BRAND_BLUE_LIGHT, hover_color="#8dd6ff",
            text_color=BRAND_GRAPHITE, corner_radius=10, command=dialog.destroy,
        )
        ok_button.pack(pady=(0, 26))

        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_y() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()

    def _current_timeline_option_label(self) -> str:
        # The dropdown's "use the active timeline" entry — shows the real
        # timeline name once known so the user can tell which one is
        # selected, while still being recognizable as that sentinel entry
        # via a startswith() check against the plain translated prefix.
        base = self._t("source_timeline")
        if self._current_timeline_name:
            return f'{base} — "{self._current_timeline_name}"'
        return base

    # ------------------------------------------------------------------
    # Screen switching (Home tasks -> wizard -> results, all inside
    # self._main_area; each screen is a persistent frame shown/hidden with
    # pack()/pack_forget() rather than destroyed and rebuilt, so widget
    # references like self.source_menu stay valid across navigation).
    # ------------------------------------------------------------------

    def _raise_screen(self, screen) -> None:
        # grid_remove()/grid() em vez de tkraise(): explícito sobre qual tela
        # fica visível (nunca duas ao mesmo tempo por ambiguidade de
        # empilhamento), e não depende de nenhuma ordem de pilha do
        # CustomTkinter — mais garantido que so tkraise() sozinho.
        for other in (
            self._home_tasks_frame, self._wizard_scope_frame, self._review_screen_frame,
            self._process_screen_frame, self._captions_frame,
        ):
            if other is not screen:
                other.grid_remove()
        screen.grid(row=0, column=0, sticky="nsew")
        self._nudge_redraw()

    def _nudge_redraw(self) -> None:
        # Bug real e reproduzível do CustomTkinter/Tk no macOS: um
        # CTkScrollableFrame que ficou escondido (grid_remove) não repinta
        # o canvas interno sozinho ao voltar a aparecer (grid) — a tela
        # fica em branco mesmo com os widgets corretamente populados por
        # dentro. Confirmado ao vivo: só reaparecia se a janela fosse
        # arrastada ou redimensionada de verdade, o que força o macOS a
        # repintar. Isso simula esse redimensionamento (1px e volta),
        # imperceptível pro usuário, só pra forçar o repaint.
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        self.geometry(f"{width}x{height + 1}")
        self.after(1, lambda: self.geometry(f"{width}x{height}"))

    def _show_home_tasks(self):
        self._raise_screen(self._home_tasks_frame)
        self._refresh_resolve_state_async()

    def _show_captions_screen(self):
        self._raise_screen(self._captions_frame)

    def _show_controls_screen(self):
        self._raise_screen(self._review_screen_frame)

    def _show_process_screen(self):
        self._raise_screen(self._process_screen_frame)

    def _show_wizard_scope(self):
        self._refresh_scope_tracks()
        self._raise_screen(self._wizard_scope_frame)

    def _show_wizard_review(self):
        self._refresh_recap_label()
        self._show_controls_screen()

    def _refresh_recap_label(self) -> None:
        scope_text = (
            self._t("review_recap_scope_whole")
            if self._scope_key == "timeline"
            else self._t("review_recap_scope_in_out")
        )
        project_name = self._project.GetName() if self._project else "—"
        self._recap_label.configure(
            text=f'{self._t("review_recap_title")}: {scope_text} · "{project_name}"'
        )

    def _build_step_header(self, parent, active_step: int, on_back=None):
        # `on_back` is the screen to return to (a bound method, e.g.
        # self._show_home_tasks) — every wizard step gets a "← Voltar" ahead
        # of the step labels so the user can bail out to pick a different
        # task instead of the one they're mid-flow on.
        outer = ctk.CTkFrame(parent, fg_color="transparent")
        outer.pack(fill="x")

        if not hasattr(self, "_step_back_buttons"):
            self._step_back_buttons = []
        if on_back is not None:
            back_button = ctk.CTkButton(
                outer,
                text=self._t("nav_back"),
                fg_color="transparent",
                hover_color=BRAND_GRAPHITE,
                text_color="#8a8f98",
                width=1,
                command=on_back,
            )
            back_button.pack(side="left", padx=(0, 12))
            self._step_back_buttons.append(back_button)

        from_ = ctk.CTkFrame(outer, fg_color="transparent")
        from_.pack(side="left")
        steps = [(1, self._t("wizard_step_scope")), (2, self._t("wizard_step_review"))]
        labels = []
        for step_number, label_text in steps:
            color = BRAND_BLUE_LIGHT if step_number == active_step else "#5a5f66"
            label = ctk.CTkLabel(
                from_, text=label_text, text_color=color, font=ctk.CTkFont(size=12, weight="bold")
            )
            label.pack(side="left", padx=(0, 16))
            labels.append(label)
        return labels

    # ------------------------------------------------------------------
    # Status box (static border color signals waiting vs. connected)
    # ------------------------------------------------------------------

    def _build_status_box(self):
        self._status_canvas = tk.Canvas(self, height=42, bg=BRAND_BG, highlightthickness=0, bd=0)
        self._status_canvas.pack(fill="x", padx=20, pady=(10, 0))

        self.status_var = ctk.StringVar(value=self._t("status_waiting"))
        self._status_text_item = None
        self._status_box_bounds = (1, 1, 560, 41)
        self._resolve_connected = False

        self._status_canvas.bind("<Configure>", lambda _e: self._redraw_status_box())
        self.status_var.trace_add("write", lambda *_: self._redraw_status_text())

        self._redraw_status_box()

    def _redraw_status_text(self):
        if self._status_text_item is not None:
            self._status_canvas.itemconfigure(self._status_text_item, text=self.status_var.get())

    def _redraw_status_box(self):
        canvas = self._status_canvas
        canvas.delete("box")
        width = canvas.winfo_width() or 560
        height = int(str(canvas["height"]))
        margin = 1
        x0, y0, x1, y1 = margin, margin, width - margin, height - margin
        outline_color = BRAND_BLUE_LIGHT if self._resolve_connected else BRAND_ATTENTION
        self._draw_rounded_rect(canvas, x0, y0, x1, y1, radius=10, color=outline_color, width=2, tag="box")
        self._status_box_bounds = (x0, y0, x1, y1)

        if self._status_text_item is not None:
            canvas.delete(self._status_text_item)
        self._status_text_item = canvas.create_text(
            width / 2, height / 2, text=self.status_var.get(), fill="#c9ccd1", anchor="center",
            font=("Helvetica", 12, "bold"),
        )

    @staticmethod
    def _draw_rounded_rect(canvas, x0, y0, x1, y1, radius, color, width, tag):
        r = radius
        canvas.create_arc(
            x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, extent=90, style="arc",
            outline=color, width=width, tags=tag,
        )
        canvas.create_arc(
            x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, extent=90, style="arc",
            outline=color, width=width, tags=tag,
        )
        canvas.create_arc(
            x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, extent=90, style="arc",
            outline=color, width=width, tags=tag,
        )
        canvas.create_arc(
            x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, extent=90, style="arc",
            outline=color, width=width, tags=tag,
        )
        canvas.create_line(x0 + r, y0, x1 - r, y0, fill=color, width=width, tags=tag)
        canvas.create_line(x0 + r, y1, x1 - r, y1, fill=color, width=width, tags=tag)
        canvas.create_line(x0, y0 + r, x0, y1 - r, fill=color, width=width, tags=tag)
        canvas.create_line(x1, y0 + r, x1, y1 - r, fill=color, width=width, tags=tag)

    # ------------------------------------------------------------------
    # Header / language
    # ------------------------------------------------------------------

    def _resolve_font_family(self, preferred: str, fallback: str | None = None) -> str | None:
        # Prefer a hand-picked pairing (e.g. brand fonts installed on this
        # machine); silently fall back when a project's machine doesn't have
        # them, rather than raising or showing tofu.
        try:
            available = set(tkfont.families())
        except tk.TclError:
            return fallback
        return preferred if preferred in available else fallback

    def _build_header(self):
        header = ctk.CTkFrame(
            self,
            fg_color=BRAND_GRAPHITE,
            corner_radius=20,
            border_width=1,
            border_color=BRAND_SEPARATOR,
        )
        header.pack(fill="x", padx=20, pady=(20, 0))

        # `center` is packed (not gridded) so it lands at the header's true
        # horizontal midpoint regardless of the language selector's width —
        # a grid with side columns sized to that selector's content would
        # otherwise nudge the center column off true-center.
        center = ctk.CTkFrame(header, fg_color="transparent")
        center.pack(pady=16)

        # Kept as an attribute — CTkImage/PhotoImage is garbage-collected
        # (and the rendered image silently disappears) if nothing holds a
        # reference to it beyond widget construction.
        self._header_badge_image = ctk.CTkImage(
            light_image=PILImage.open(ICON_BADGE_PATH),
            dark_image=PILImage.open(ICON_BADGE_PATH),
            size=(52, 52),
        )
        ctk.CTkLabel(center, image=self._header_badge_image, text="").pack()

        heading_family = self._resolve_font_family(HEADING_FONT_FAMILY)
        heading_font = (
            ctk.CTkFont(family=heading_family, size=22)
            if heading_family
            else ctk.CTkFont(size=20, weight="bold")
        )
        ctk.CTkLabel(
            center, text="HYPECUT", text_color=BRAND_BLUE_LIGHT, font=heading_font
        ).pack(pady=(8, 0))

        subtitle_family = self._resolve_font_family(SUBTITLE_FONT_FAMILY)
        subtitle_font = (
            ctk.CTkFont(family=subtitle_family, size=13)
            if subtitle_family
            else ctk.CTkFont(size=12)
        )
        self._subtitle_label = ctk.CTkLabel(
            center, text=self._t("app_subtitle"), text_color="#8a8f98", font=subtitle_font
        )
        self._subtitle_label.pack()

        # Botão de "fixar no topo": espelha a posição do seletor de idioma,
        # do outro lado do cabeçalho. Cor cheia = ativo (padrão), contorno
        # apagado = desativado — sem precisar de texto/tooltip pra entender.
        # Ícone SF Symbols "pin" (Apple), não emoji — mantido em duas cores
        # (branco/cinza-apagado) porque CTkButton não retinge imagem sozinho.
        assets_dir = Path(__file__).resolve().parent / "assets"
        self._pin_icon_active = ctk.CTkImage(
            light_image=PILImage.open(assets_dir / "icon_pin.png"),
            dark_image=PILImage.open(assets_dir / "icon_pin.png"),
            size=(16, 16),
        )
        self._pin_icon_inactive = ctk.CTkImage(
            light_image=PILImage.open(assets_dir / "icon_pin_muted.png"),
            dark_image=PILImage.open(assets_dir / "icon_pin_muted.png"),
            size=(16, 16),
        )
        self._pin_button = ctk.CTkButton(
            header,
            text="",
            image=self._pin_icon_inactive,
            width=32,
            height=32,
            corner_radius=10,
            command=self._toggle_always_on_top,
        )
        self._pin_button.place(relx=0.0, rely=0.5, anchor="w", x=14)
        self._update_pin_button_style()

        language_border = ctk.CTkFrame(header, fg_color=BRAND_BLUE, corner_radius=10)
        language_border.place(relx=1.0, rely=0.5, anchor="e", x=-14)
        self.language_var = ctk.StringVar(value=LANGUAGE_LABELS[self.lang])
        self.language_menu = ctk.CTkOptionMenu(
            language_border,
            variable=self.language_var,
            values=[LANGUAGE_LABELS[k] for k in LANGUAGE_KEYS],
            fg_color=BRAND_GRAPHITE_DARK,
            button_color=BRAND_BLUE,
            button_hover_color=BRAND_BLUE_LIGHT,
            dropdown_fg_color=BRAND_GRAPHITE_DARK,
            dropdown_hover_color=BRAND_BLUE,
            text_color=BRAND_WHITE,
            width=90,
            command=self._on_language_selected,
        )
        self.language_menu.pack(padx=2, pady=2)

    def _toggle_always_on_top(self) -> None:
        self._always_on_top = not self._always_on_top
        self.attributes("-topmost", self._always_on_top)
        self._update_pin_button_style()

    def _update_pin_button_style(self) -> None:
        if self._always_on_top:
            self._pin_button.configure(fg_color=BRAND_BLUE, hover_color=BRAND_BLUE_LIGHT, image=self._pin_icon_active)
        else:
            self._pin_button.configure(fg_color=BRAND_GRAPHITE_DARK, hover_color=BRAND_GRAPHITE, image=self._pin_icon_inactive)

    def _on_language_selected(self, selected_label: str):
        new_lang = next(k for k, label in LANGUAGE_LABELS.items() if label == selected_label)
        if new_lang == self.lang:
            return
        self.lang = new_lang
        self._apply_language()

    def _apply_language(self):
        self._subtitle_label.configure(text=self._t("app_subtitle"))

        self._source_label.configure(text=self._t("source_label"))
        self._engine_label.configure(text=self._t("engine_label"))
        self._duration_label.configure(text=self._t("duration_label"))

        source_values = self.source_menu.cget("values")
        was_timeline = self.source_var.get() not in source_values or any(
            self.source_var.get().startswith(STRINGS[k]["source_timeline"]) for k in LANGUAGE_KEYS
        )
        current_option = self._current_timeline_option_label()
        translated_source_values = [current_option] + [
            v
            for v in source_values
            if not any(v.startswith(STRINGS[k]["source_timeline"]) for k in LANGUAGE_KEYS)
        ]
        self.source_menu.configure(values=translated_source_values)
        if was_timeline or self.source_var.get() == "":
            self.source_var.set(current_option)

        self.engine_var.set(self._t(f"engine_{self._engine_key}"))
        for key, card in self._engine_card_widgets.items():
            header_row, detail_label, desc_label = card.winfo_children()
            title_label = header_row.winfo_children()[0]
            title_label.configure(text=self._t(f"engine_{key}"))
            desc_label.configure(text=self._t(f"engine_{key}_desc"))
            detail_label.configure(text=self._t(f"engine_{key}_detail"))

        self.duration_var.set(self._t(f"duration_{self._duration_key}"))
        for key, card in self._duration_card_widgets.items():
            header_row, desc_label = card.winfo_children()[1], card.winfo_children()[2]
            title_label = header_row.winfo_children()[0]
            title_label.configure(text=self._t(f"duration_{key}"))
            desc_label.configure(text=self._t(f"duration_{key}_desc"))

        if not self.analyze_button.cget("text") == self._t("analyzing"):
            self.analyze_button.configure(text=self._t("analyze"))

        self.music_sync_switch.configure(text=self._t("music_sync_label"))
        self.music_choose_button.configure(text=self._t("music_sync_choose"))
        if self._detected_beat_info is None:
            self.music_status_label.configure(text=self._t("music_sync_none"))

        self._set_update_state(self._update_state, self._t(f"update_{self._update_state}"))

        if self._project is not None:
            self.status_var.set(self._t("status_connected", name=self._project.GetName()))
        else:
            self.status_var.set(self._t("status_waiting"))

        # Home tasks screen
        self._home_title_label.configure(text=self._t("home_tasks_title"))
        self._home_subtitle_label.configure(text=self._t("home_tasks_subtitle"))
        for key, (title_label, desc_label) in self._task_row_labels.items():
            title_label.configure(text=self._t(f"task_{key}_title"))
            desc_label.configure(text=self._t(f"task_{key}_desc"))

        # Captions screen
        self._captions_title_label.configure(text=self._t("task_captions_title"))
        self._captions_subtitle_label.configure(text=self._t("task_captions_desc"))
        self._captions_choose_button.configure(text=self._t("captions_choose_file"))

        # Wizard step headers (scope screen + review/controls screen)
        for button in getattr(self, "_step_back_buttons", []):
            button.configure(text=self._t("nav_back"))
        for labels in (self._scope_step_header_labels, self._review_step_header_labels):
            labels[0].configure(text=self._t("wizard_step_scope"))
            labels[1].configure(text=self._t("wizard_step_review"))

        # Scope screen
        self._scope_title_label.configure(text=self._t("scope_title"))
        self._scope_subtitle_label.configure(text=self._t("scope_subtitle"))
        self._scope_whole_button.configure(text=self._t("scope_whole_timeline"))
        self._scope_in_out_button.configure(text=self._t("scope_in_out"))
        self._scope_in_out_note.configure(text=self._t("scope_in_out_soon_note"))
        self._scope_tracks_title_label.configure(text=self._t("scope_tracks_title"))
        self._scope_validate_button.configure(text=self._t("scope_validate_button"))
        self._refresh_scope_tracks()

        # Preset section
        self._preset_label_widget.configure(text=self._t("preset_label"))
        for key, button in self._preset_buttons.items():
            button.configure(text=self._t(f"preset_{key}"))
        self._preset_desc_label.configure(text=self._t(f"preset_{self._preset_key}_desc"))
        if self._preset_detail_label.winfo_ismapped():
            self._preset_detail_label.configure(text=self._t(f"preset_{self._preset_key}_detail"))
        self._preset_unsupported_label.configure(text=self._t("preset_weights_unsupported_note"))

        # Fine-tune box
        self._fine_tune_label_widget.configure(text=self._t("fine_tune_label"))
        self._fine_tune_not_yet_applied_label.configure(text=self._t("fine_tune_not_yet_applied_note"))
        self._refresh_fine_tune_description()

    def _build_update_controls(self, parent):
        # Small and secondary — roughly a fifth of the window's width, tucked
        # above the version line at the bottom, not a prominent top control.
        self.update_button = ctk.CTkButton(
            parent,
            text=self._t("update_idle"),
            width=120,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_BLUE,
            text_color=BRAND_WHITE,
            command=self._on_update_clicked,
        )
        self.update_button.pack()

    def _set_update_state(self, state: str, text: str):
        self._update_state = state
        fg_color, text_color = UPDATE_STATE_COLORS[state]
        self.update_button.configure(
            text=text,
            fg_color=fg_color,
            text_color=text_color,
            state="disabled" if state in ("checking", "downloading") else "normal",
        )

    def _on_update_clicked(self):
        if self._update_state == "available":
            self._set_update_state("downloading", self._t("update_downloading"))
            threading.Thread(target=self._apply_update, daemon=True).start()
        else:
            self._set_update_state("checking", self._t("update_checking"))
            threading.Thread(target=self._check_for_update, daemon=True).start()

    def _run_git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, timeout=30, check=True
        )
        return result.stdout.strip()

    def _check_for_update(self):
        try:
            self._run_git("fetch", "origin", "main")
            local_commit = self._run_git("rev-parse", "HEAD")
            remote_commit = self._run_git("rev-parse", "origin/main")
        except Exception:
            self.after(0, lambda: self._set_update_state("idle", self._t("update_idle")))
            return

        if local_commit == remote_commit:
            self.after(0, lambda: self._set_update_state("updated", self._t("update_updated")))
        else:
            self.after(0, lambda: self._set_update_state("available", self._t("update_available")))

    def _apply_update(self):
        try:
            self._run_git("pull", "origin", "main")
        except Exception as exc:
            self.after(
                0,
                lambda exc=exc: self._show_alert("error", self._t("update_apply_failed", error=exc)),
            )
            self.after(0, lambda: self._set_update_state("available", self._t("update_available")))
            return
        self.after(0, lambda: self._set_update_state("updated", self._t("update_updated_restart")))

    # ------------------------------------------------------------------
    # DaVinci Resolve connection
    # ------------------------------------------------------------------

    def _wait_for_resolve(self):
        # Roda até conseguir conectar — o usuário pode abrir o Resolve
        # e um projeto a qualquer momento depois do HypeCut já estar aberto.
        while True:
            try:
                resolve_app = rc.get_resolve_app()
                project = rc.get_current_project(resolve_app)
                bin_names = rc.list_bin_names(project)
            except rc.ResolveConnectionError:
                time.sleep(2)
                continue
            self.after(0, lambda: self._on_resolve_connected(project, bin_names))
            return

    def _on_resolve_connected(self, project, bin_names: list[str]):
        self._project = project
        self._resolve_connected = True
        current_timeline = project.GetCurrentTimeline()
        self._current_timeline_name = current_timeline.GetName() if current_timeline else None
        self.status_var.set(self._t("status_connected", name=project.GetName()))
        self._redraw_status_box()
        current_option = self._current_timeline_option_label()
        self.source_menu.configure(values=[current_option] + bin_names)
        self.source_var.set(current_option)
        self.analyze_button.configure(state="normal")

    def _on_resolve_disconnected(self) -> None:
        # Resolve estava conectado e não está mais (fechou, ou trocou de
        # projeto de um jeito que a API não alcança mais) — volta pro estado
        # de "aguardando" em vez de manter informação desatualizada na tela.
        self._project = None
        self._resolve_connected = False
        self._current_timeline_name = None
        self.status_var.set(self._t("status_waiting"))
        self._redraw_status_box()
        self.analyze_button.configure(state="disabled")

    def _refresh_resolve_state_async(self) -> None:
        # Faz uma checagem pontual (sem loop/retry) do estado atual do
        # Resolve — projeto, timeline corrente, bins disponíveis — e
        # atualiza a tela com o que achar. Chamado toda vez que volta pra
        # tela inicial, pra não ficar com informação parada de antes (o
        # usuário pode ter trocado de timeline ou de projeto nesse meio
        # tempo). Roda em thread separada pra não travar a UI enquanto
        # espera a resposta do Resolve.
        threading.Thread(target=self._refresh_resolve_state, daemon=True).start()

    def _refresh_resolve_state(self) -> None:
        try:
            resolve_app = rc.get_resolve_app()
            project = rc.get_current_project(resolve_app)
            bin_names = rc.list_bin_names(project)
        except rc.ResolveConnectionError:
            if self._resolve_connected:
                self.after(0, self._on_resolve_disconnected)
            return
        self.after(0, lambda: self._on_resolve_connected(project, bin_names))

    # ------------------------------------------------------------------
    # Form controls
    # ------------------------------------------------------------------

    def _option_menu(self, parent, variable, values, command=None):
        # Field border: wrap the field in a slightly larger, darker-blue
        # frame and inset the field itself by a couple of pixels, so the
        # frame's fill reads as a border ring — CTkOptionMenu has no
        # border_width of its own. Action buttons use the lighter blue
        # fill instead (see _build_action_controls).
        border = ctk.CTkFrame(parent, fg_color=BRAND_BLUE, corner_radius=10)
        menu = ctk.CTkOptionMenu(
            border,
            variable=variable,
            values=values,
            fg_color=BRAND_GRAPHITE_DARK,
            button_color=BRAND_BLUE,
            button_hover_color=BRAND_BLUE_LIGHT,
            dropdown_fg_color=BRAND_GRAPHITE_DARK,
            dropdown_hover_color=BRAND_BLUE,
            text_color=BRAND_WHITE,
            anchor="center",
            command=command,
        )
        menu.pack(fill="x", padx=2, pady=2)
        return border, menu

    def _build_source_controls(self, parent):
        self._source_label = ctk.CTkLabel(
            parent, text=self._t("source_label"), text_color=BRAND_BLUE_LIGHT, font=self._label_font
        )
        self._source_label.pack(anchor="w", padx=16, pady=(16, 0))
        self.source_var = ctk.StringVar(value=self._t("source_timeline"))
        source_border, self.source_menu = self._option_menu(
            parent, self.source_var, [self._t("source_timeline")]
        )
        source_border.pack(fill="x", padx=16, pady=(4, 0))

    def _build_engine_controls(self, parent):
        self._engine_label = ctk.CTkLabel(
            parent, text=self._t("engine_label"), text_color=BRAND_BLUE_LIGHT, font=self._label_font
        )
        self._engine_label.pack(anchor="w", padx=16, pady=(16, 0))

        self._engine_cards_row = ctk.CTkFrame(parent, fg_color="transparent")
        self._engine_cards_row.pack(fill="x", padx=16, pady=(6, 0))
        for i in range(len(ENGINE_KEYS)):
            self._engine_cards_row.grid_columnconfigure(i, weight=1)

        self._engine_card_widgets: dict[str, ctk.CTkFrame] = {}
        for i, key in enumerate(ENGINE_KEYS):
            card = self._build_option_card(
                self._engine_cards_row,
                title=self._t(f"engine_{key}"),
                description=self._t(f"engine_{key}_desc"),
                selected=(key == self._engine_key),
                on_click=lambda key=key: self._on_engine_card_selected(key),
                detail_text=self._t(f"engine_{key}_detail"),
            )
            card.grid(row=0, column=i, sticky="nsew", padx=4)
            self._engine_card_widgets[key] = card

        self.engine_var = ctk.StringVar(value=self._t(f"engine_{self._engine_key}"))
        self.engine_menu = _FakeEngineMenu(self)

    def _on_engine_card_selected(self, key: str) -> None:
        from hypecut.gui.app import BRAND_BLUE, BRAND_SEPARATOR

        self._engine_key = key
        self.engine_var.set(self._t(f"engine_{key}"))
        for card_key, card in self._engine_card_widgets.items():
            card.configure(border_color=BRAND_BLUE if card_key == key else BRAND_SEPARATOR)
        if hasattr(self, "_preset_buttons"):
            self._refresh_preset_buttons()
        if hasattr(self, "_fine_tune_description_label"):
            self._refresh_fine_tune_description()

    def _build_duration_controls(self, parent):
        from hypecut.gui.duration_previews import DURATION_PREVIEW_PATHS, ensure_duration_preview_assets

        ensure_duration_preview_assets()

        self._duration_label = ctk.CTkLabel(
            parent, text=self._t("duration_label"), text_color=BRAND_BLUE_LIGHT, font=self._label_font
        )
        self._duration_label.pack(anchor="w", padx=16, pady=(16, 0))

        self._duration_cards_row = ctk.CTkFrame(parent, fg_color="transparent")
        self._duration_cards_row.pack(fill="x", padx=16, pady=(6, 0))
        for i in range(len(DURATION_KEYS)):
            self._duration_cards_row.grid_columnconfigure(i, weight=1)

        self._duration_card_widgets: dict[str, ctk.CTkFrame] = {}
        for i, key in enumerate(DURATION_KEYS):
            card = self._build_option_card(
                self._duration_cards_row,
                title=self._t(f"duration_{key}"),
                description=self._t(f"duration_{key}_desc"),
                selected=(key == self._duration_key),
                on_click=lambda key=key: self._on_duration_card_selected(key),
                image_path=DURATION_PREVIEW_PATHS[key],
            )
            card.grid(row=0, column=i, sticky="nsew", padx=4)
            self._duration_card_widgets[key] = card

        # StringVar/duration_var kept for parity with existing tests and the
        # language-switch refresh logic — cards are the real UI now, but the
        # underlying "selected label" state stays a plain string.
        self.duration_var = ctk.StringVar(value=self._t(f"duration_{self._duration_key}"))
        self.duration_menu = _FakeDurationMenu(self)

    def _on_duration_card_selected(self, key: str) -> None:
        from hypecut.gui.app import BRAND_BLUE, BRAND_SEPARATOR

        self._duration_key = key
        self.duration_var.set(self._t(f"duration_{key}"))
        for card_key, card in self._duration_card_widgets.items():
            card.configure(border_color=BRAND_BLUE if card_key == key else BRAND_SEPARATOR)
        if hasattr(self, "_fine_tune_description_label"):
            self._refresh_fine_tune_description()

    def _build_preset_controls(self, parent):
        label_row = ctk.CTkFrame(parent, fg_color="transparent")
        label_row.pack(fill="x", padx=16, pady=(16, 0))
        self._preset_label_widget = ctk.CTkLabel(
            label_row, text=self._t("preset_label"), text_color=BRAND_BLUE_LIGHT, font=self._label_font
        )
        self._preset_label_widget.pack(side="left")
        self._preset_info_button = ctk.CTkButton(
            label_row, text="ⓘ", width=18, height=18, corner_radius=9, fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_BLUE, font=ctk.CTkFont(size=10), command=self._toggle_preset_detail,
        )
        self._preset_info_button.pack(side="left", padx=(6, 0))

        self._preset_buttons_row = ctk.CTkFrame(parent, fg_color="transparent")
        self._preset_buttons_row.pack(fill="x", padx=16, pady=(6, 0))

        self._preset_buttons: dict[str, ctk.CTkButton] = {}
        for key in PRESET_KEYS:
            button = ctk.CTkButton(
                self._preset_buttons_row,
                text=self._t(f"preset_{key}"),
                width=0,
                hover_color=BRAND_GRAPHITE,
                corner_radius=10,
                command=lambda key=key: self._on_preset_selected(key),
            )
            button.pack(side="left", padx=(0, 6))
            self._preset_buttons[key] = button

        self._preset_desc_label = ctk.CTkLabel(
            parent, text="", text_color="#8a8f98", font=ctk.CTkFont(size=11), wraplength=460, justify="left"
        )
        self._preset_desc_label.pack(anchor="w", padx=16, pady=(6, 0))

        self._preset_detail_label = ctk.CTkLabel(
            parent, text="", text_color="#8a8f98", font=ctk.CTkFont(size=11), wraplength=460, justify="left"
        )

        self._preset_unsupported_label = ctk.CTkLabel(
            parent, text=self._t("preset_weights_unsupported_note"), text_color=BRAND_ATTENTION,
            font=ctk.CTkFont(size=11), wraplength=460, justify="left",
        )

        self._refresh_preset_buttons()

    def _toggle_preset_detail(self) -> None:
        if self._preset_detail_label.winfo_ismapped():
            self._preset_detail_label.pack_forget()
        else:
            self._preset_detail_label.configure(text=self._t(f"preset_{self._preset_key}_detail"))
            self._preset_detail_label.pack(anchor="w", padx=16, pady=(4, 0))
        # Force the geometry manager to resolve mapping synchronously — see
        # the matching note in _refresh_preset_buttons.
        self.update_idletasks()

    def _on_preset_selected(self, key: str) -> None:
        self._preset_key = key
        self._refresh_preset_buttons()

    def _refresh_preset_buttons(self) -> None:
        for key, button in self._preset_buttons.items():
            button.configure(fg_color=BRAND_BLUE if key == self._preset_key else BRAND_GRAPHITE_DARK)
        self._preset_desc_label.configure(text=self._t(f"preset_{self._preset_key}_desc"))
        if self._engine_key == "A" or self._preset_key == "standard":
            self._preset_unsupported_label.pack_forget()
        else:
            self._preset_unsupported_label.pack(anchor="w", padx=16, pady=(2, 0))
        if self._preset_detail_label.winfo_ismapped():
            self._preset_detail_label.configure(text=self._t(f"preset_{self._preset_key}_detail"))
        # Force the geometry manager to resolve mapping synchronously —
        # without this, winfo_ismapped() can lag behind a pack()/pack_forget()
        # toggle until the next idle cycle runs.
        self.update_idletasks()

    def _build_fine_tune_controls(self, parent):
        self._fine_tune_label_widget = ctk.CTkLabel(
            parent, text=self._t("fine_tune_label"), text_color=BRAND_BLUE_LIGHT, font=self._label_font
        )
        self._fine_tune_label_widget.pack(anchor="w", padx=16, pady=(16, 0))

        self._fine_tune_box = ctk.CTkTextbox(parent, height=60, fg_color=BRAND_GRAPHITE_DARK, text_color=BRAND_WHITE)
        self._fine_tune_box.pack(fill="x", padx=16, pady=(6, 0))
        self._fine_tune_box.insert("1.0", "")
        self._fine_tune_box.bind("<KeyRelease>", lambda _e: self._refresh_fine_tune_description())

        # Always-visible disclosure: this text is not yet wired into the
        # analysis engine, so nothing in the UI should imply it changes
        # scoring — see scope_in_out_soon_note for the equivalent pattern.
        self._fine_tune_not_yet_applied_label = ctk.CTkLabel(
            parent,
            text=self._t("fine_tune_not_yet_applied_note"),
            text_color=BRAND_ATTENTION,
            font=ctk.CTkFont(size=11),
            wraplength=460,
            justify="left",
        )
        self._fine_tune_not_yet_applied_label.pack(anchor="w", padx=16, pady=(4, 0))

        self._fine_tune_description_label = ctk.CTkLabel(
            parent, text="", text_color="#8a8f98", font=ctk.CTkFont(size=11), wraplength=460, justify="left"
        )
        self._fine_tune_description_label.pack(anchor="w", padx=16, pady=(6, 0))
        self._refresh_fine_tune_description()

    def _refresh_fine_tune_description(self) -> None:
        self._fine_tune_text = self._fine_tune_box.get("1.0", "end").strip()
        duration_text = self._t(f"duration_{self._duration_key}")
        engine_text = self._t(f"engine_{self._engine_key}")
        description = f'{self._t("fine_tune_description_prefix")} {duration_text} usando {engine_text}.'
        self._fine_tune_description_label.configure(text=description)

    def _build_action_controls(self, parent):
        # Sincronia com musica e opcional (item #1 do backlog) — o pipeline
        # visual do HypeCut continua funcionando sozinho, sem nenhum audio,
        # por padrao. So quando o usuario liga o toggle e escolhe uma
        # trilha e que a batida real e detectada (hypecut.beat_detection).
        self._music_path = None
        self._detected_beat_info = None

        music_row = ctk.CTkFrame(parent, fg_color="transparent")
        music_row.pack(fill="x", padx=16, pady=(0, 8))

        self._music_sync_var = ctk.BooleanVar(value=False)
        self.music_sync_switch = ctk.CTkSwitch(
            music_row,
            text=self._t("music_sync_label"),
            variable=self._music_sync_var,
            onvalue=True,
            offvalue=False,
            progress_color=BRAND_BLUE,
            font=ctk.CTkFont(size=12),
            command=self._on_music_sync_toggled,
        )
        self.music_sync_switch.pack(anchor="w")

        self.music_choose_button = ctk.CTkButton(
            music_row,
            text=self._t("music_sync_choose"),
            width=140,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_GRAPHITE,
            text_color=BRAND_WHITE,
            state="disabled",
            command=self._on_choose_music_clicked,
        )
        self.music_choose_button.pack(anchor="w", pady=(6, 0))

        self.music_status_label = ctk.CTkLabel(
            music_row, text=self._t("music_sync_none"), text_color="#8a8f98", font=ctk.CTkFont(size=11)
        )
        self.music_status_label.pack(anchor="w", pady=(4, 0))

        self.analyze_button = ctk.CTkButton(
            parent,
            text=self._t("analyze"),
            fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_GRAPHITE,
            text_color=BRAND_BLUE_LIGHT,
            corner_radius=12,
            font=self._heading_font,
            command=self._on_analyze_clicked,
            state="disabled",
        )
        self.analyze_button.pack(fill="x", padx=16, pady=16)

    def _on_music_sync_toggled(self) -> None:
        enabled = self._music_sync_var.get()
        self.music_choose_button.configure(state="normal" if enabled else "disabled")
        if not enabled:
            self._music_path = None
            self._detected_beat_info = None
            self.music_status_label.configure(text=self._t("music_sync_none"))

    def _on_choose_music_clicked(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("music_sync_choose"),
            filetypes=[("Áudio", "*.mp3 *.wav *.m4a *.aac *.flac"), ("Todos", "*.*")],
        )
        if not path:
            return
        self._music_path = path
        self._detected_beat_info = None
        self.music_status_label.configure(text=self._t("music_sync_detecting"))
        threading.Thread(target=self._detect_music_beats, args=(path,), daemon=True).start()

    def _detect_music_beats(self, path: str) -> None:
        try:
            info = detect_beats(path)
        except Exception as exc:
            self.after(0, lambda: self.music_status_label.configure(text=self._t("music_sync_failed", error=str(exc))))
            return
        self._detected_beat_info = info
        name = os.path.basename(path)
        self.after(
            0,
            lambda: self.music_status_label.configure(
                text=self._t("music_sync_detected", bpm=info.tempo_bpm, name=name)
            ),
        )

    # ------------------------------------------------------------------
    # Progress panel (shown in the results area while a pipeline runs)
    # ------------------------------------------------------------------

    def _build_progress_view(self):
        for widget in self._results_frame.winfo_children():
            widget.destroy()
        if getattr(self, "_sparkle_animation_job", None) is not None:
            self.after_cancel(self._sparkle_animation_job)
            self._sparkle_animation_job = None

        # Painel "encaixado" um tom mais escuro que o card externo
        # (results_frame já tem borda hairline própria) em vez de repetir
        # a borda de novo aqui dentro — evita moldura dupla e usa camadas
        # de tom, no mesmo espírito do resto do restyle inspirado em Apple.
        card = ctk.CTkFrame(self._results_frame, fg_color=BRAND_GRAPHITE_DARK, corner_radius=16)
        card.pack(fill="x", padx=20, pady=20)

        self._progress_sparkle_canvas = tk.Canvas(
            card, width=64, height=64, bg=BRAND_GRAPHITE_DARK, highlightthickness=0, bd=0
        )
        self._progress_sparkle_canvas.pack(pady=(28, 8))
        self._sparkle_phase = 0.0
        self._start_progress_sparkle_animation()

        self._progress_bar = ctk.CTkProgressBar(
            card, progress_color=BRAND_BLUE_LIGHT, fg_color=BRAND_GRAPHITE
        )
        self._progress_bar.pack(fill="x", padx=24, pady=(8, 6))
        self._progress_bar.set(0.0)

        self._progress_status_label = ctk.CTkLabel(
            card, text="", text_color="#c9ccd1", font=ctk.CTkFont(size=12)
        )
        self._progress_status_label.pack(pady=(0, 4))

        self._time_saved_label = ctk.CTkLabel(
            card, text="", text_color=BRAND_BLUE_LIGHT, font=ctk.CTkFont(size=11)
        )
        self._time_saved_label.pack(pady=(0, 16))

        self._progress_stage_widgets = {}
        for stage_key in PROGRESS_STAGE_KEYS:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=32, pady=5, anchor="w")
            dot = ctk.CTkLabel(row, text="○", text_color="#5a5f66", font=ctk.CTkFont(size=14), width=20)
            dot.pack(side="left")
            label = ctk.CTkLabel(
                row, text=self._t(f"stage_{stage_key}"), text_color="#5a5f66", font=ctk.CTkFont(size=13)
            )
            label.pack(side="left", padx=(6, 0))
            self._progress_stage_widgets[stage_key] = (dot, label)

        self._cancel_analysis_button = ctk.CTkButton(
            card,
            text=self._t("cancel_analysis"),
            fg_color="transparent",
            border_width=1,
            border_color=BRAND_RED,
            hover_color=BRAND_GRAPHITE_DARK,
            text_color=BRAND_RED,
            corner_radius=10,
            command=self._on_cancel_analysis_clicked,
        )
        self._cancel_analysis_button.pack(padx=32, pady=(8, 24), anchor="w")

        self._current_progress_stage = None

    def _start_progress_sparkle_animation(self):
        self._animate_progress_sparkle()

    def _stop_progress_sparkle_animation(self):
        if getattr(self, "_sparkle_animation_job", None) is not None:
            self.after_cancel(self._sparkle_animation_job)
            self._sparkle_animation_job = None

    def _animate_progress_sparkle(self):
        canvas = self._progress_sparkle_canvas
        canvas.delete("sparkle")

        t = (math.sin(self._sparkle_phase) + 1.0) / 2.0  # 0..1..0 loop
        t = t * t * (3.0 - 2.0 * t)  # smoothstep easing
        color = self._lerp_color(BRAND_BLUE, BRAND_BLUE_LIGHT, t)

        cx, cy = 32, 32
        outer, inner = 26, 10
        points = []
        for i in range(8):
            angle = math.pi / 4 * i
            radius = outer if i % 2 == 0 else inner
            points.append(cx + radius * math.cos(angle))
            points.append(cy + radius * math.sin(angle))
        canvas.create_polygon(points, fill=color, outline="", tags="sparkle", smooth=True)

        self._sparkle_phase += 0.08
        self._sparkle_animation_job = self.after(60, self._animate_progress_sparkle)

    @staticmethod
    def _lerp_color(c1: str, c2: str, t: float) -> str:
        t = max(0.0, min(1.0, t))
        r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
        r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
        r = round(r1 + (r2 - r1) * t)
        g = round(g1 + (g2 - g1) * t)
        b = round(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _format_duration(total_seconds: float) -> str:
        total_seconds = max(0, int(total_seconds))
        minutes, seconds = divmod(total_seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}h{minutes:02d}m"
        return f"{minutes}m{seconds:02d}s"

    def _update_time_saved_label(self) -> None:
        elapsed = time.time() - self._analysis_start_time
        saved = max(0.0, self._raw_duration_analyzed - elapsed)
        self._time_saved_label.configure(
            text=self._t("time_saved_label", value=self._format_duration(saved))
        )

    def _set_progress(self, stage_key: str, fraction_within_stage: float = 0.0, **status_kwargs):
        start, end = PROGRESS_STAGE_BOUNDS[stage_key]
        overall = start + (end - start) * max(0.0, min(1.0, fraction_within_stage))
        self._progress_bar.set(overall)
        self._progress_status_label.configure(
            text=self._t(f"progress_status_{stage_key}", **status_kwargs)
        )

        if stage_key == self._current_progress_stage:
            return
        self._current_progress_stage = stage_key
        current_index = PROGRESS_STAGE_KEYS.index(stage_key)
        for i, key in enumerate(PROGRESS_STAGE_KEYS):
            dot, label = self._progress_stage_widgets[key]
            if i < current_index:
                dot.configure(text="✓", text_color=BRAND_GREEN)
                label.configure(text_color=BRAND_GREEN)
            elif i == current_index:
                dot.configure(text="●", text_color=BRAND_BLUE_LIGHT)
                label.configure(text_color=BRAND_BLUE_LIGHT)
            else:
                dot.configure(text="○", text_color="#5a5f66")
                label.configure(text_color="#5a5f66")

    # ------------------------------------------------------------------
    # Analysis pipeline
    # ------------------------------------------------------------------

    def _on_analyze_clicked(self):
        self._cancel_requested.clear()
        self.analyze_button.configure(state="disabled", text=self._t("analyzing"))
        self._build_progress_view()
        self._show_process_screen()
        self._set_progress("fetch", 0.0)
        source_label = self.source_var.get()
        source_name = (
            None if source_label.startswith(self._t("source_timeline")) else source_label
        )
        engine_key = self._engine_key
        duration_key = self._duration_key
        threading.Thread(
            target=self._run_pipeline, args=(source_name, engine_key, duration_key), daemon=True
        ).start()

    def _on_cancel_analysis_clicked(self):
        # Não dá pra interromper no meio de um score_segment já em andamento
        # (a chamada ao OpenCV/mediapipe é bloqueante) — o cancelamento vale
        # a partir do próximo clipe da fila, então o botão avisa que está
        # "encerrando" até o loop realmente parar.
        self._cancel_requested.set()
        self._cancel_analysis_button.configure(state="disabled", text=self._t("cancelling"))

    def _build_engine_instance(self, engine_key: str):
        engine_class = ENGINE_CLASSES[engine_key]
        if engine_key == "A":
            weights = preset_weights_for_engine_a(self._preset_key)
            return engine_class(weights=weights) if weights else engine_class()
        return engine_class()

    def _run_pipeline(self, source_name: str | None, engine_key: str, duration_key: str):
        # Marcado True só bem no final, junto com _show_results — qualquer
        # saída antes disso (cancelado, sem clipes válidos, erro de conexão
        # com o Resolve, exceção inesperada) significa que a tela de
        # resultado nunca vai aparecer, então o finally abaixo devolve o
        # usuário pra tela de configuração em vez de deixá-lo parado na tela
        # de progresso sem ter como sair dela a não ser reabrindo a ferramenta.
        reached_results = False
        try:
            resolve_app = rc.get_resolve_app()
            self._project = rc.get_current_project(resolve_app)

            if source_name is None:
                timeline = self._project.GetCurrentTimeline()
                if timeline is None:
                    raise rc.ResolveConnectionError(self._t("no_current_timeline"))
                source_clips = rc.list_clips_in_timeline(timeline)
            else:
                source_clips = rc.list_clips_in_bin(self._project, source_name)

            self.after(0, lambda: self._set_progress("fetch", 1.0))

            engine = self._build_engine_instance(engine_key)
            total_clips = len(source_clips)
            scored_segments = []
            skipped_clips = []
            self._analysis_start_time = time.time()
            self._raw_duration_analyzed = 0.0
            cancelled = False
            for index, clip in enumerate(source_clips, start=1):
                if self._cancel_requested.is_set():
                    cancelled = True
                    break
                self.after(
                    0,
                    lambda index=index, name=clip.name: self._set_progress(
                        "scoring", (index - 1) / total_clips, current=index, total=total_clips, name=name
                    ),
                )
                try:
                    scenes = detect_scenes(clip.file_path)
                except Exception:
                    skipped_clips.append(clip.name)
                    continue
                if scenes:
                    self._raw_duration_analyzed += scenes[-1][1]
                    self.after(0, self._update_time_saved_label)
                for start_sec, end_sec in scenes:
                    try:
                        result = engine.score_segment(clip.file_path, start_sec, end_sec)
                    except Exception:
                        skipped_clips.append(clip.name)
                        continue
                    is_drone = is_drone_clip(clip.name) or is_drone_clip(os.path.basename(clip.file_path))
                    scored_segments.append(
                        ScoredSegment(
                            source_clip=clip,
                            start_sec=start_sec,
                            end_sec=end_sec,
                            score=result["combined"],
                            is_drone=is_drone,
                            sharpness_norm=result["sharpness_norm"],
                            motion_norm=result["motion_norm"],
                            face_norm=result["face_norm"],
                        )
                    )

            if cancelled:
                self.after(0, lambda: self._show_alert("info", self._t("analysis_cancelled")))
                return

            if skipped_clips:
                skipped_names = ", ".join(sorted(set(skipped_clips)))
                self.after(
                    0,
                    lambda: self._show_alert(
                        "warning", self._t("some_clips_skipped", names=skipped_names)
                    ),
                )

            if not scored_segments:
                self.after(0, lambda: self._show_alert("warning", self._t("no_valid_clips")))
                return

            self.after(0, lambda: self._set_progress("options", 0.0))
            target_range = DURATION_RANGES[duration_key]
            options = generate_options(scored_segments, target_range)

            # Item #14: se o usuario ligou a sincronia com musica (item #1)
            # e uma trilha ja teve a batida detectada, soma uma 4a opcao
            # que casa os clipes com a intensidade musical real, em vez de
            # so os 3 criterios visuais padrao.
            if self._detected_beat_info is not None:
                windows = compute_intensity_windows(self._detected_beat_info, total_duration=target_range[1])
                matched_segments = match_segments_to_windows(scored_segments, windows)
                if matched_segments:
                    overall = round(sum(s.score for s in matched_segments) / len(matched_segments), 1)
                    options = options + [
                        CutOption(
                            label=self._t("option_music_synced"),
                            segments=matched_segments,
                            overall_score=overall,
                            color_band=score_to_band(overall),
                        )
                    ]
            self.after(0, lambda: self._set_progress("options", 1.0))

            if all(o.overall_score < 70 for o in options):
                self.after(0, lambda: self._show_alert("warning", self._t("no_strong_cut")))

            self.after(0, lambda: self._set_progress("timelines", 0.0))
            self._candidates = build_candidate_timelines(self._project, options)
            self.after(0, lambda: self._set_progress("timelines", 1.0))
            reached_results = True
            self.after(0, lambda: self._show_results(options))
        except rc.ResolveConnectionError as exc:
            self.after(0, lambda exc=exc: self._show_alert("error", str(exc)))
        except Exception as exc:
            self.after(
                0, lambda exc=exc: self._show_alert("error", self._t("unexpected_error", error=exc))
            )
        finally:
            frame_metrics.release_cached_captures()
            self.after(0, lambda: self.analyze_button.configure(state="normal", text=self._t("analyze")))
            self.after(0, self._stop_progress_sparkle_animation)
            self.after(
                0,
                lambda: self._cancel_analysis_button.configure(
                    state="normal", text=self._t("cancel_analysis")
                ),
            )
            if not reached_results:
                # Cancelado, sem clipes válidos, ou erro — sem isso o usuário
                # ficava preso na tela de progresso, tendo que reabrir a
                # ferramenta pra voltar a configurar uma nova análise.
                self.after(0, self._show_controls_screen)

    def _show_results(self, options):
        self._show_process_screen()
        for widget in self._results_frame.winfo_children():
            widget.destroy()

        # Cada opção já processada fica disponível pra escolha — inclusive
        # depois de você já ter finalizado uma outra. Nada aqui é apagado
        # automaticamente; reprocessar do zero (254 clipes, CPU/GPU) só pra
        # recuperar uma opção descartada não faz sentido.
        self._result_choose_buttons: dict[str, ctk.CTkButton] = {}
        for option, (candidate_name, _timeline) in zip(options, self._candidates):
            band_color = COLOR_BAND_HEX[option.color_band]
            text_color = COLOR_BAND_TEXT[option.color_band]
            row = ctk.CTkFrame(self._results_frame, fg_color=band_color, corner_radius=14)
            row.pack(fill="x", pady=5)

            label_text = f"{option.label} — {option.overall_score:.0f} {self._t('points')}"
            if option.color_band == "vermelho":
                label_text += f"  {self._t('not_recommended')}"
            ctk.CTkLabel(row, text=label_text, text_color=text_color, font=self._label_font).pack(
                side="left", padx=12, pady=10
            )

            choose_button = ctk.CTkButton(
                row,
                text=self._t("choose"),
                fg_color=BRAND_BLUE_LIGHT,
                hover_color="#8dd6ff",
                text_color=BRAND_GRAPHITE,
                corner_radius=10,
                command=lambda name=candidate_name: self._on_choose(name),
            )
            choose_button.pack(side="right", padx=12, pady=10)
            self._result_choose_buttons[candidate_name] = choose_button

    def _on_choose(self, chosen_name: str):
        if not self._candidates:
            return
        final_name = ctk.CTkInputDialog(text=self._t("final_name_prompt"), title="HypeCut").get_input()
        if not final_name:
            return
        finalize_choice(self._project, self._candidates, chosen_name, final_name)
        # Só desabilita o botão da opção que acabou de virar timeline final —
        # as outras continuam ali, prontas pra escolher depois, sem precisar
        # rodar a análise de novo.
        button = self._result_choose_buttons.get(chosen_name)
        if button is not None:
            button.configure(state="disabled", text=self._t("already_created"))
        self._show_alert("info", self._t("timeline_ready", name=final_name))


def main():
    # O OpenCV usa todos os núcleos disponíveis por padrão pra decode/color
    # conversion — é o motivo do processo aparecer com 800%+ de CPU no
    # Monitor de Atividade durante a análise. Limitamos pela metade (mínimo
    # 2) pra deixar a máquina responsiva enquanto analisa, sem matar o
    # throughput. Ajuste esse número se quiser priorizar velocidade máxima
    # em vez de deixar espaço pra outras coisas rodarem junto.
    cv2.setNumThreads(max(2, (os.cpu_count() or 4) // 2))

    ctk.set_appearance_mode("dark")
    app = HypeCutApp()
    app.mainloop()


if __name__ == "__main__":
    main()
