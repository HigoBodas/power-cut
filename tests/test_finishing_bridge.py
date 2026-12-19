from types import SimpleNamespace

import bridge
from hypecut.finishing import energy
from hypecut.finishing.planner import Action, Clip


def test_resumo_do_plano():
    acoes = [Action("transition", 0, "PFX Spin", 8), Action("effect", 1, "PFX Tremor"), Action("effect", 2, "PFX Tremor")]
    r = bridge._resumo_plano(acoes)
    assert r == {"transitions": 1, "effects": 2, "by_name": {"PFX Spin": 1, "PFX Tremor": 2}}


def test_beats_para_frames():
    info = SimpleNamespace(tempo_bpm=120.0, beats=[0.5, 1.0, 1.52])
    assert bridge._beats_para_frames(info, 24) == [12, 24, 36]


class FakeMpi:
    def __init__(self, caminho, fps="25"):
        self.caminho, self.fps = caminho, fps

    def GetClipProperty(self, chave=None):
        if chave == "FPS":
            return self.fps
        return {"File Path": self.caminho, "FPS": self.fps}


class FakeItem:
    def __init__(self, mpi, offset):
        self.mpi, self.offset = mpi, offset

    def GetMediaPoolItem(self):
        return self.mpi

    def GetLeftOffset(self):
        return self.offset


def test_medir_energias_usa_fps_do_clipe_e_tolera_falha(monkeypatch):
    chamadas = []

    def falso(caminho, ini, fim):
        chamadas.append((caminho, ini, fim))
        if caminho == "ruim.mp4":
            raise RuntimeError("arquivo corrompido")
        return 0.8

    monkeypatch.setattr(energy, "clip_energy", falso)
    monkeypatch.setattr(bridge, "_progress", lambda *a, **k: None)
    clips = [Clip(0, 0, 48), Clip(1, 48, 96), Clip(2, 96, 120)]
    itens = [FakeItem(FakeMpi("a.mp4", "25"), 50), FakeItem(FakeMpi("ruim.mp4"), 0), FakeItem(None, 0)]
    r = bridge._medir_energias(1, clips, itens, 24.0)
    assert r == [0.8, 0.5, 0.5]
    assert chamadas[0] == ("a.mp4", 2.0, 4.0)  # 50/25 s; 48 frames a 24 fps = 2 s
