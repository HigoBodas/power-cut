"""Planejador do Acabamento: decide onde entram transições e efeitos POWER FX. Não toca no Resolve."""
from __future__ import annotations

import random
from dataclasses import dataclass

TRANSICOES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]
IMPACTO = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Blur de Velocidade"]
CALMO = "PFX Push-In Lento"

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
         seed: int = 0) -> list[Action]:
    if intensity not in TAXA_TRANSICAO:
        raise ValueError(f"intensidade desconhecida: {intensity}")
    rng = random.Random(seed)
    beats = beats or []
    minimo = int(round(0.5 * fps))
    acoes: list[Action] = []

    # ── transições ─────────────────────────────────────────────
    candidatos = []
    for a, b in zip(clips, clips[1:]):
        if a.length < minimo or b.length < minimo:
            continue
        prioridade = (1 if _na_batida(a.end, beats) else 0, rng.random())
        candidatos.append((prioridade, a, b))
    total_cortes = max(len(clips) - 1, 0)
    alvo = round(total_cortes * TAXA_TRANSICAO[intensity])
    escolhidos = sorted(candidatos, key=lambda c: c[0], reverse=True)[:alvo]
    escolhidos.sort(key=lambda c: c[1].index)
    ultimo = None
    for _, a, b in escolhidos:
        opcoes = [n for n in TRANSICOES if n != ultimo]
        nome = rng.choice(opcoes)
        dur = min(int(round(DURACAO_PADRAO_S * fps)), int(0.4 * min(a.length, b.length)))
        acoes.append(Action("transition", a.index, nome, dur))
        ultimo = nome

    # ── efeitos de câmera ──────────────────────────────────────
    ultimo_impacto = -10
    ultimo_efeito = None
    for c in clips:
        comeca_na_batida = _na_batida(c.start, beats)
        energia = c.energy + (0.15 if comeca_na_batida else 0.0)
        if energia >= LIMIAR_IMPACTO[intensity] and c.length >= minimo:
            if intensity == "sutil" and c.index - ultimo_impacto <= 1:
                continue
            nome = rng.choice([n for n in IMPACTO if n != ultimo_efeito])
            acoes.append(Action("effect", c.index, nome))
            ultimo_impacto, ultimo_efeito = c.index, nome
        elif c.energy < 0.35 and c.length > 3 * fps and rng.random() < 0.6:
            acoes.append(Action("effect", c.index, CALMO))
    return acoes
