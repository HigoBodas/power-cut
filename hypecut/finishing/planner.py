"""Planejador do Acabamento: decide onde entram transições e efeitos POWER FX. Não toca no Resolve."""
from __future__ import annotations

import random
from dataclasses import dataclass

TRANSICOES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]
IMPACTO = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Blur de Velocidade"]
CALMO = "PFX Push-In Lento"

ESTILOS = {
    "viral": {"transicoes": TRANSICOES, "impacto": IMPACTO, "calmo": [CALMO], "look": None},
    "cinema": {"transicoes": ["PFX Whip Pan", "PFX Desfoque Rack"],
               "impacto": ["PFX Câmera na Mão"], "calmo": [CALMO, "PFX Foco Revelação"],
               "look": "PFX Cinema Frio"},
    "breakdown": {"transicoes": ["PFX Stretch Wipe", "PFX Mosaico", "PFX Glitch RGB", "PFX Flash Branco"],
                  "impacto": ["PFX Minimax", "PFX Bolinhas", "PFX Pixel Stretch", "PFX Ponto de Luz"],
                  "calmo": ["PFX Poeira", "PFX Partículas"], "look": None},
}

TAXA_TRANSICAO = {"sutil": 1 / 6, "viral": 1 / 3, "insano": 2 / 3}
LIMIAR_IMPACTO = {"sutil": 0.85, "viral": 0.65, "insano": 0.45}
DURACAO_PADRAO_S = 0.4
TOLERANCIA_BATIDA = 2  # quadros


@dataclass
class Clip:
    index: int
    start: int
    end: int
    energy: float = 0.5

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass
class Action:
    kind: str
    clip_index: int
    name: str
    duration: int = 0


def _na_batida(quadro: int, beats: list[int]) -> bool:
    return any(abs(quadro - b) <= TOLERANCIA_BATIDA for b in beats)


def plan(clips: list[Clip], fps: float, intensity: str = "viral", beats: list[int] | None = None,
         seed: int = 0, style: str = "viral") -> list[Action]:
    if style not in ESTILOS:
        raise ValueError(f"estilo desconhecido: {style}")
    cfg = ESTILOS[style]
    if intensity not in TAXA_TRANSICAO:
        raise ValueError(f"intensidade desconhecida: {intensity}")
    rng = random.Random(seed)
    beats = beats or []
    minimo = int(round(0.5 * fps))
    acoes: list[Action] = []

    # ── transições ─────────────────────────────────────────────
    forcada = False
    if style == "cinema" and len(clips) >= 2 and clips[0].length >= minimo and clips[1].length >= minimo \
            and clips[0].end == clips[1].start:
        dur0 = min(int(round(DURACAO_PADRAO_S * fps)), int(0.4 * min(clips[0].length, clips[1].length)))
        acoes.append(Action("transition", clips[0].index, "PFX Whip Pan", dur0))
        forcada = True
    candidatos = []
    for a, b in zip(clips, clips[1:]):
        if forcada and a.index == clips[0].index:
            continue
        if a.length < minimo or b.length < minimo:
            continue
        if a.end != b.start:  # vão entre os clipes: não é um corte
            continue
        prioridade = (1 if _na_batida(a.end, beats) else 0, rng.random())
        candidatos.append((prioridade, a, b))
    total_cortes = max(len(clips) - 1, 0)
    alvo = round(total_cortes * TAXA_TRANSICAO[intensity])
    if forcada:
        alvo = max(alvo - 1, 0)
    escolhidos = sorted(candidatos, key=lambda c: c[0], reverse=True)[:alvo]
    escolhidos.sort(key=lambda c: c[1].index)
    ultimo = "PFX Whip Pan" if forcada else None
    for _, a, b in escolhidos:
        opcoes = [n for n in cfg["transicoes"] if n != ultimo] or list(cfg["transicoes"])
        nome = rng.choice(opcoes)
        dur = min(int(round(DURACAO_PADRAO_S * fps)), int(0.4 * min(a.length, b.length)))
        acoes.append(Action("transition", a.index, nome, dur))
        ultimo = nome

    # ── efeitos de câmera ──────────────────────────────────────
    ultimo_impacto = -10
    ultimo_efeito = None
    one_frame: set[int] = set()
    if style == "breakdown":
        for c in clips:
            gatilho = _na_batida(c.start, beats) if beats else c.energy >= 0.8
            if gatilho and c.length >= minimo and (c.index - 1) not in one_frame:
                acoes.append(Action("effect", c.index, "PFX One Frame"))
                one_frame.add(c.index)
    if style == "cinema" and clips and clips[0].length >= minimo:
        acoes.append(Action("effect", clips[0].index, "PFX Foco Revelação"))
    for c in clips:
        if c.index in one_frame or (style == "cinema" and c is clips[0]):
            continue
        comeca_na_batida = _na_batida(c.start, beats)
        energia = c.energy + (0.15 if comeca_na_batida else 0.0)
        if energia >= LIMIAR_IMPACTO[intensity] and c.length >= minimo:
            if intensity == "sutil" and c.index - ultimo_impacto <= 1:
                continue
            nome = rng.choice([n for n in cfg["impacto"] if n != ultimo_efeito] or list(cfg["impacto"]))
            acoes.append(Action("effect", c.index, nome))
            ultimo_impacto, ultimo_efeito = c.index, nome
        elif c.energy < 0.35 and c.length > 3 * fps and rng.random() < 0.6:
            calmos = cfg["calmo"]
            nome = calmos[0] if len(calmos) == 1 else rng.choice(calmos)
            acoes.append(Action("effect", c.index, nome))
    if cfg["look"]:
        acoes.append(Action("look", -1, cfg["look"]))
    return acoes
