"""Aplica o plano do Acabamento numa cópia da timeline (API do Resolve 21.2.1)."""
from __future__ import annotations

import os
from collections import Counter

from hypecut.finishing.planner import Action, Clip
from hypecut.resolve_connector import safe_timeline_name

NATIVE_FALLBACK = {
    "PFX Whip Pan": "Blur Dissolve",
    "PFX Zoom Through": "Cross Dissolve",
    "PFX Flash Branco": "Dip To Color Dissolve",
    "PFX Glitch RGB": "Cross Dissolve",
    "PFX Spin": "Blur Dissolve",
    "PFX Slide Blur": "Push",
}

MAX_TENTATIVAS_NOME = 20


def read_clips(timeline):
    base = timeline.GetStartFrame()
    itens = [i for i in (timeline.GetItemListInTrack("video", 1) or []) if i.GetType() != "transition"]
    clips = [Clip(k, int(i.GetStart() - base), int(i.GetEnd() - base)) for k, i in enumerate(itens)]
    return clips, itens


def duplicate(timeline, suffix=" · Acabamento"):
    """Duplica a timeline (a original nunca é alterada). Nome tomado: tenta ' 2', ' 3'..."""
    base = safe_timeline_name(timeline.GetName() + suffix)
    for n in range(1, MAX_TENTATIVAS_NOME + 1):
        nome = base if n == 1 else f"{base} {n}"
        copia = timeline.DuplicateTimeline(nome)
        if copia is not None:
            return copia
    raise RuntimeError("O DaVinci não conseguiu duplicar a timeline")


def _transicao(item, acao):
    opts = {"type": acao.name, "category": "fusion", "position": "end", "alignment": "center",
            "duration": max(acao.duration, 2)}
    if item.AddTransition(opts) is not None:
        return "ok"
    nativa = dict(opts, type=NATIVE_FALLBACK.get(acao.name, "Cross Dissolve"), category="simple")
    return "reserva" if item.AddTransition(nativa) is not None else "falhou"


def _grade_local(item):
    """True só se a versão de cor atual é local (versionType 0). Qualquer dúvida = inseguro."""
    try:
        v = item.GetCurrentVersion()
        return isinstance(v, dict) and v.get("versionType") == 0
    except Exception:
        return False


def _aplicar_look(itens, nome, lut_prefix, r):
    """SetLUT só aceita LUTs dentro da pasta de LUTs do Resolve: caminho relativo a ela."""
    caminho = f"{lut_prefix}/{nome}.cube"
    ok = 0
    falhou = False
    remota = False
    for item in itens:
        if not _grade_local(item):
            remota = True  # grade remota é compartilhada entre timelines: mexeria na original
            continue
        try:
            if item.SetLUT(1, caminho):
                ok += 1
                continue
        except Exception:
            pass
        falhou = True
    if remota:
        r["failed"].append(f"{nome} (look: grade remota)")
    if falhou:
        r["failed"].append(f"{nome} (look)")
    if ok:
        r["look"] = nome


def apply(timeline_copy, actions, comps_dir, lut_prefix="PowerCut"):
    _, itens = read_clips(timeline_copy)
    r = {"transitions": 0, "effects": 0, "fallbacks": 0, "failed": [], "by_name": Counter(), "look": None}
    for acao in actions:
        if acao.kind == "look":
            _aplicar_look(itens, acao.name, lut_prefix, r)
    for acao in actions:
        if acao.kind == "look":
            continue
        if acao.clip_index < 0:
            r["failed"].append(f"{acao.name} (índice inválido)")
            continue
        if acao.clip_index >= len(itens):
            continue
        item = itens[acao.clip_index]
        rotulo = f"{acao.name} (clipe {acao.clip_index + 1})"
        try:
            if acao.kind == "transition":
                res = _transicao(item, acao)
                if res == "falhou":
                    r["failed"].append(rotulo)
                    continue
                r["transitions"] += 1
                r["fallbacks"] += res == "reserva"
            else:
                caminho = os.path.join(comps_dir, acao.name + ".comp")
                if not os.path.isfile(caminho) or item.ImportFusionComp(caminho) is None:
                    r["failed"].append(rotulo)
                    continue
                r["effects"] += 1
            r["by_name"][acao.name] += 1
        except Exception:
            r["failed"].append(rotulo)
    r["by_name"] = dict(r["by_name"])
    return r
