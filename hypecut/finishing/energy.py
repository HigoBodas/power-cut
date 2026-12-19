"""Energia de um trecho: diferença média entre quadros amostrados (rápido, sem IA)."""
from __future__ import annotations

import cv2
import numpy as np


def clip_energy(file_path, start_sec, end_sec, samples=3):
    cap = cv2.VideoCapture(file_path)
    if not cap.isOpened():
        return 0.5
    try:
        dur = max(end_sec - start_sec, 0.04)
        quadros = []
        for k in range(samples + 1):
            cap.set(cv2.CAP_PROP_POS_MSEC, (start_sec + dur * k / samples * 0.98) * 1000)
            ok, f = cap.read()
            if not ok:
                continue
            quadros.append(cv2.cvtColor(cv2.resize(f, (160, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32))
        if len(quadros) < 2:
            return 0.5
        difs = [float(np.mean(np.abs(a - b))) / 255.0 for a, b in zip(quadros, quadros[1:])]
        return float(min(1.0, np.mean(difs) * 6))
    finally:
        cap.release()


def normalize(values):
    if not values:
        return []
    lo, hi = np.percentile(values, 10), np.percentile(values, 90)
    if hi - lo < 1e-9:
        return [0.5 for _ in values]
    return [float(min(1.0, max(0.0, (v - lo) / (hi - lo)))) for v in values]
