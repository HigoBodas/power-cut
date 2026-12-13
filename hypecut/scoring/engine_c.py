from hypecut.scoring.engine_b import EngineB
from hypecut.scoring.frame_metrics import motion_score, read_sample_frames, read_frame_at

_THIRDS_POINTS = [(1 / 3, 1 / 3), (2 / 3, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 2 / 3)]


def composition_score(center_x: float, center_y: float) -> float:
    distances = [((center_x - px) ** 2 + (center_y - py) ** 2) ** 0.5 for px, py in _THIRDS_POINTS]
    closest = min(distances)
    return float(max(0.0, 1.0 - closest / 0.5))


class EngineC:
    name = "Motor C — Avançado"

    def __init__(self, weights: dict[str, float] | None = None):
        self._base = EngineB(weights=weights)

    def score_segment(self, file_path: str, start_sec: float, end_sec: float) -> dict:
        base = self._base.score_segment(file_path, start_sec, end_sec)

        comp_score = 0.5
        mid_frame = read_frame_at(file_path, (start_sec + end_sec) / 2)
        if mid_frame is not None:
            center = self._base.detect_face_center(mid_frame)
            if center is not None:
                comp_score = composition_score(*center)

        stability = self._stability_score(file_path, start_sec, end_sec)

        combined = round(base["combined"] * 0.6 + comp_score * 20 + stability * 20, 1)
        # composição e estabilidade não entram nos 3 componentes recombináveis
        # (sharpness/motion/face) — só o que já vem do motor B de base.
        return {
            "combined": combined,
            "sharpness_norm": base["sharpness_norm"],
            "motion_norm": base["motion_norm"],
            "face_norm": base["face_norm"],
        }

    def _stability_score(self, file_path: str, start_sec: float, end_sec: float) -> float:
        frames = read_sample_frames(file_path, start_sec, end_sec)
        if len(frames) < 2:
            return 0.5

        diffs = [motion_score(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
        avg_diff = sum(diffs) / len(diffs)
        jitter_penalty = min(1.0, avg_diff / 60.0)
        return float(1.0 - jitter_penalty)
