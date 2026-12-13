import os

import cv2
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from hypecut.scoring.frame_metrics import sharpness_score, motion_score, read_sample_frames

_MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "blaze_face_short_range.tflite")


def _create_face_detector():
    options = vision.FaceDetectorOptions(base_options=BaseOptions(model_asset_path=_MODEL_PATH))
    return vision.FaceDetector.create_from_options(options)


class EngineB:
    name = "Motor B — Preciso"

    def __init__(self, weights: dict[str, float] | None = None):
        self._face_detector = _create_face_detector()
        self._weights = weights or {"sharpness": 0.3, "motion": 0.4, "face": 0.3}

    def _detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        return self._face_detector.detect(mp_image)

    def detect_face_center(self, frame):
        result = self._detect(frame)
        if not result.detections:
            return None
        height, width = frame.shape[:2]
        box = result.detections[0].bounding_box
        cx = (box.origin_x + box.width / 2) / width
        cy = (box.origin_y + box.height / 2) / height
        return (cx, cy)

    def _face_score(self, frame) -> float:
        result = self._detect(frame)
        if not result.detections:
            return 0.0
        height, width = frame.shape[:2]
        frame_area = height * width
        best = max(d.bounding_box.width * d.bounding_box.height for d in result.detections)
        return float(min(1.0, (best / frame_area) * 6))

    def score_segment(self, file_path: str, start_sec: float, end_sec: float) -> dict:
        frames = read_sample_frames(file_path, start_sec, end_sec)
        if not frames:
            return {"combined": 0.0, "sharpness_norm": 0.0, "motion_norm": 0.0, "face_norm": 0.0}

        sharpness = sum(sharpness_score(f) for f in frames) / len(frames)
        motion = _average_motion(frames)
        face = sum(self._face_score(f) for f in frames) / len(frames)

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
