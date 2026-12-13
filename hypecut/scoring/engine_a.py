from hypecut.scoring.frame_metrics import (
    sharpness_score,
    motion_score,
    face_presence_score_haar,
    load_haar_cascade,
    read_sample_frames,
)


class EngineA:
    name = "Motor A — Leve"

    DEFAULT_WEIGHTS = {"sharpness": 0.3, "motion": 0.4, "face": 0.3}

    def __init__(self, weights: dict[str, float] | None = None):
        self._cascade = load_haar_cascade()
        self._weights = weights or dict(self.DEFAULT_WEIGHTS)

    def score_segment(self, file_path: str, start_sec: float, end_sec: float) -> dict:
        frames = read_sample_frames(file_path, start_sec, end_sec)
        if not frames:
            return {"combined": 0.0, "sharpness_norm": 0.0, "motion_norm": 0.0, "face_norm": 0.0}

        sharpness = sum(sharpness_score(f) for f in frames) / len(frames)
        motion = _average_motion(frames)
        face = sum(face_presence_score_haar(f, self._cascade) for f in frames) / len(frames)

        sharpness_norm = min(1.0, sharpness / 500.0)
        motion_norm = min(1.0, motion / 30.0)

        combined = (
            self._weights["sharpness"] * sharpness_norm
            + self._weights["motion"] * motion_norm
            + self._weights["face"] * face
        )
        return {
            "combined": round(combined * 100, 1),
            "sharpness_norm": sharpness_norm,
            "motion_norm": motion_norm,
            "face_norm": face,
        }


def _average_motion(frames: list) -> float:
    if len(frames) < 2:
        return 0.0
    diffs = [motion_score(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
    return sum(diffs) / len(diffs)
