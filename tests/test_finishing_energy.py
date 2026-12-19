import numpy as np
import cv2

from hypecut.finishing.energy import clip_energy, normalize


def _video(path, movendo):
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (160, 90))
    for i in range(48):
        f = np.zeros((90, 160, 3), np.uint8)
        x = (i * 6) % 140 if movendo else 40
        f[30:60, x:x + 20] = 255
        out.write(f)
    out.release()


def test_movimento_tem_mais_energia(tmp_path):
    parado, mexendo = tmp_path / "p.mp4", tmp_path / "m.mp4"
    _video(parado, False)
    _video(mexendo, True)
    assert clip_energy(str(mexendo), 0, 2) > clip_energy(str(parado), 0, 2)


def test_arquivo_invalido_da_meio_termo():
    assert clip_energy("/nao/existe.mp4", 0, 1) == 0.5


def test_normalize():
    assert normalize([]) == []
    r = normalize([0.0, 1.0, 2.0, 3.0, 100.0])
    assert min(r) == 0.0 and max(r) == 1.0
    assert normalize([5.0, 5.0]) == [0.5, 0.5]
