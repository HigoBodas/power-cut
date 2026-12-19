"""Tempo estimado restante da análise.

O peso de cada clipe é a duração dele em segundos: um clipe de 3 minutos
demora mais para analisar que um de 5 segundos, então contar só clipes
erraria muito numa timeline com durações variadas. A velocidade usada é a
média desde o início (material analisado / tempo gasto), que é estável e
melhora sozinha conforme a análise anda.
"""
from __future__ import annotations


def clip_weight_seconds(media_pool_item) -> float | None:
    """Duração do clipe em segundos lida do Resolve, ou None se não der."""
    try:
        props = media_pool_item.GetClipProperty() or {}
        frames = float(props.get("Frames") or 0)
        fps = float(props.get("FPS") or 0)
    except Exception:
        return None
    if frames <= 0 or fps <= 0:
        return None
    return frames / fps


def fill_missing_weights(weights: list[float | None]) -> list[float]:
    """Clipe sem duração conhecida recebe a média dos outros (ou 1)."""
    known = [w for w in weights if w and w > 0]
    default = sum(known) / len(known) if known else 1.0
    return [w if w and w > 0 else default for w in weights]


class EtaEstimator:
    def __init__(self, total_weight: float, min_elapsed: float = 5.0, min_fraction: float = 0.01):
        self.total_weight = max(float(total_weight), 1e-9)
        self.min_elapsed = min_elapsed
        self.min_fraction = min_fraction

    def fraction(self, done_weight: float) -> float:
        return min(1.0, max(0.0, done_weight / self.total_weight))

    def remaining_seconds(self, done_weight: float, elapsed: float) -> float | None:
        """Segundos que faltam, ou None enquanto ainda não dá para estimar."""
        frac = self.fraction(done_weight)
        if elapsed < self.min_elapsed or frac < self.min_fraction:
            return None
        if frac >= 1.0:
            return 0.0
        rate = done_weight / elapsed  # segundos de material por segundo de relógio
        return (self.total_weight - done_weight) / rate


def format_eta(seconds: float | None) -> str:
    if seconds is None:
        return "calculando…"
    seconds = max(0, int(round(seconds)))
    if seconds < 60:
        return "menos de 1 min"
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"~{minutes} min"
    hours, minutes = divmod(minutes, 60)
    return f"~{hours}h{minutes:02d}"
