"""Fine-tune presets for HypeCut's visual scoring engines.

Only Engine A exposes separately-named weights today (sharpness/motion/
face), so presets only reweight Engine A. When Engine B or C is the
selected engine, the preset still records the user's intent (used for the
recap text and the future timeline description) but has no numeric effect
on scoring — the review screen shows a small note in that case instead of
silently pretending the preset changed anything.
"""

PRESET_KEYS = ["standard", "funny", "educational", "political", "emotional"]

# None means "keep EngineA.DEFAULT_WEIGHTS" (no override).
PRESET_ENGINE_A_WEIGHTS: dict[str, dict[str, float] | None] = {
    "standard": None,
    "funny": {"sharpness": 0.2, "motion": 0.2, "face": 0.6},
    "educational": {"sharpness": 0.5, "motion": 0.1, "face": 0.4},
    "political": {"sharpness": 0.6, "motion": 0.05, "face": 0.35},
    "emotional": {"sharpness": 0.2, "motion": 0.3, "face": 0.5},
}


def preset_weights_for_engine_a(preset_key: str) -> dict[str, float] | None:
    return PRESET_ENGINE_A_WEIGHTS[preset_key]
