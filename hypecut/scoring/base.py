from dataclasses import dataclass
from typing import Protocol


@dataclass
class SourceClip:
    media_pool_item: object
    file_path: str
    name: str


def is_drone_clip(name: str) -> bool:
    return name.upper().startswith("DJI")


@dataclass
class ScoredSegment:
    source_clip: SourceClip
    start_sec: float
    end_sec: float
    score: float
    is_drone: bool
    # Componentes normalizados (0-1) que compuseram `score` com os pesos
    # padrão do motor. Guardados à parte pra permitir gerar as 3 opções com
    # critérios diferentes (ex.: priorizar movimento vs. rosto) sem precisar
    # reanalisar o vídeo de novo — só recombinar esses números já prontos.
    sharpness_norm: float = 0.0
    motion_norm: float = 0.0
    face_norm: float = 0.0


class ScoringEngine(Protocol):
    name: str

    def score_segment(self, file_path: str, start_sec: float, end_sec: float) -> float:
        ...
