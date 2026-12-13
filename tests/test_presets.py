from hypecut.gui.presets import PRESET_KEYS, PRESET_ENGINE_A_WEIGHTS, preset_weights_for_engine_a


def test_preset_keys_are_exactly_the_five_defined():
    assert PRESET_KEYS == ["standard", "funny", "educational", "political", "emotional"]


def test_every_preset_has_an_engine_a_weight_entry():
    assert set(PRESET_ENGINE_A_WEIGHTS.keys()) == set(PRESET_KEYS)


def test_non_standard_weights_sum_to_one():
    for key in PRESET_KEYS:
        weights = PRESET_ENGINE_A_WEIGHTS[key]
        if weights is None:
            continue
        assert abs(sum(weights.values()) - 1.0) < 1e-9, key


def test_preset_weights_for_engine_a_returns_none_for_standard():
    assert preset_weights_for_engine_a("standard") is None


def test_preset_weights_for_engine_a_returns_dict_for_funny():
    weights = preset_weights_for_engine_a("funny")
    assert weights == {"sharpness": 0.2, "motion": 0.2, "face": 0.6}
