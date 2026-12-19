from types import SimpleNamespace

import bridge
from hypecut.finishing import energy
from hypecut.finishing.planner import Action, Clip


def test_resumo_do_plano():
    acoes = [Action("transition", 0, "PFX Spin", 8), Action("effect", 1, "PFX Tremor"), Action("effect", 2, "PFX Tremor")]
    r = bridge._resumo_plano(acoes)
    assert r == {"transitions": 1, "effects": 2, "look": None, "by_name": {"PFX Spin": 1, "PFX Tremor": 2}}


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


def test_nome_base():
    assert bridge._nome_base("X · Acabamento") == "X"
    assert bridge._nome_base("X · Acabamento 2") == "X"
    assert bridge._nome_base("X · Acabamento 2 · Acabamento") == "X"
    assert bridge._nome_base("X") is None


class FakeTl:
    def __init__(self, nome):
        self.nome = nome

    def GetName(self):
        return self.nome


class FakeProj:
    def __init__(self, nomes, atual):
        self.tls = [FakeTl(n) for n in nomes]
        self.atual = atual

    def GetTimelineCount(self):
        return len(self.tls)

    def GetTimelineByIndex(self, i):
        return self.tls[i - 1]

    def GetCurrentTimeline(self):
        return next(t for t in self.tls if t.nome == self.atual)


def _fake_resolve(monkeypatch, proj):
    from hypecut import resolve_connector as rc
    monkeypatch.setattr(rc, "get_resolve_app", lambda: None)
    monkeypatch.setattr(rc, "get_current_project", lambda app: proj)


def test_timeline_atual_usa_base_quando_atual_e_copia(monkeypatch):
    proj = FakeProj(["X", "X · Acabamento"], "X · Acabamento")
    _fake_resolve(monkeypatch, proj)
    assert bridge._timeline_atual({})[1].nome == "X"


def test_timeline_atual_source_e_erro(monkeypatch):
    proj = FakeProj(["X", "Y"], "Y")
    _fake_resolve(monkeypatch, proj)
    assert bridge._timeline_atual({"source": "X"})[1].nome == "X"
    import pytest
    with pytest.raises(RuntimeError, match="Timeline 'Z' não encontrada"):
        bridge._timeline_atual({"source": "Z"})
    assert bridge._timeline_atual({})[1].nome == "Y"


def test_resumo_inclui_look_sem_contar_como_efeito():
    acoes = [Action("effect", 1, "PFX Tremor"), Action("look", -1, "PFX Cinema Frio")]
    r = bridge._resumo_plano(acoes)
    assert r["look"] == "PFX Cinema Frio" and r["effects"] == 1


def test_montar_plano_repassa_estilo(monkeypatch):
    from hypecut.finishing import applier, planner
    visto = {}
    monkeypatch.setattr(applier, "read_clips", lambda tl: ([Clip(0, 0, 48)], [None]))
    monkeypatch.setattr(bridge, "_medir_energias", lambda *a: [0.5])
    monkeypatch.setattr(planner, "plan", lambda *a, **k: visto.update(a=a, k=k) or [])
    tl = SimpleNamespace(GetSetting=lambda k: "24")
    bridge._montar_plano(1, {"style": "cinema"}, tl)
    assert "cinema" in visto["a"] or visto["k"].get("style") == "cinema"
    bridge._montar_plano(1, {}, tl)
    assert "viral" in visto["a"] or visto["k"].get("style") == "viral"


# ── cache de energia, avisos de batida, apply ───────────────────────

class CItem:
    def __init__(self, caminho):
        self.mpi = FakeMpi(caminho)
        self.comps, self.trans = [], []

    def GetMediaPoolItem(self):
        return self.mpi

    def GetLeftOffset(self):
        return 0

    def GetStart(self):
        return self.s

    def GetEnd(self):
        return self.e

    def GetType(self):
        return "video"


def _tl_com_itens(nome, trechos, uid="uid-1"):
    itens = []
    for (s, e, caminho) in trechos:
        it = CItem(caminho)
        it.s, it.e = s, e
        itens.append(it)
    return SimpleNamespace(
        GetSetting=lambda k: "24", GetStartFrame=lambda: 0, GetName=lambda: nome,
        GetUniqueId=lambda: uid, GetItemListInTrack=lambda kind, idx: itens, itens=itens)


def test_energia_em_cache_na_segunda_montagem(monkeypatch):
    bridge._CACHE_ENERGIA.clear()
    chamadas = []
    monkeypatch.setattr(bridge, "_medir_energias", lambda *a: chamadas.append(1) or [0.5, 0.7])
    tl = _tl_com_itens("X", [(0, 48, "a.mp4"), (48, 96, "b.mp4")])
    bridge._montar_plano(1, {"seed": 1}, tl)
    bridge._montar_plano(1, {"seed": 2, "style": "cinema", "intensity": "insano"}, tl)
    assert len(chamadas) == 1
    tl2 = _tl_com_itens("X", [(0, 48, "a.mp4"), (48, 100, "b.mp4")])  # lista de clipes mudou
    bridge._montar_plano(1, {}, tl2)
    assert len(chamadas) == 2
    tl3 = _tl_com_itens("X", [(0, 48, "a.mp4"), (48, 96, "c.mp4")])  # outra mídia
    bridge._montar_plano(1, {}, tl3)
    assert len(chamadas) == 3
    bridge._CACHE_ENERGIA.clear()


def test_falha_nas_batidas_segue_sem_elas_com_aviso(monkeypatch):
    bridge._CACHE_ENERGIA.clear()
    monkeypatch.setattr(bridge, "_medir_energias", lambda *a: [0.5, 0.5])
    import hypecut.beat_detection as bd

    def boom(p):
        raise RuntimeError("sem ffmpeg")
    monkeypatch.setattr(bd, "detect_beats", boom)
    tl = _tl_com_itens("X", [(0, 48, "a.mp4"), (48, 96, "b.mp4")])
    clips, acoes, avisos = bridge._montar_plano(1, {"music_path": "m.mp3"}, tl)
    assert avisos == ["Não deu para ler as batidas da música; segui sem elas."]
    assert len(clips) == 2
    bridge._CACHE_ENERGIA.clear()
    assert bridge._montar_plano(1, {}, tl)[2] == []
    bridge._CACHE_ENERGIA.clear()


class ApplyTl:
    def __init__(self, nome, duplicar=True):
        self.nome, self.duplicar = nome, duplicar
        self.itens_tocados = []
        self.copia = None

    def GetName(self):
        return self.nome

    def DuplicateTimeline(self, nome):
        if not self.duplicar:
            return None
        self.copia = ApplyTl(nome)
        return self.copia


def _apply_setup(monkeypatch, tl, proj):
    from hypecut.finishing import applier
    from powerfx import instalar
    _fake_resolve(monkeypatch, proj)
    respostas = []
    monkeypatch.setattr(bridge, "_respond", lambda rid, **k: respostas.append(k))
    monkeypatch.setattr(bridge, "_progress", lambda *a, **k: None)
    monkeypatch.setattr(instalar, "gerar", lambda *a, **k: None)
    monkeypatch.setattr(instalar, "instalar", lambda *a, **k: None)
    monkeypatch.setattr(bridge, "_montar_plano", lambda *a: ([Clip(0, 0, 48)], [Action("effect", 0, "PFX Tremor")], []))
    return applier, respostas


class ApplyProj(FakeProj):
    def __init__(self, tl):
        self.tls = [tl]
        self.atual = tl.nome
        self.definida = None

    def GetCurrentTimeline(self):
        return self.tls[0]

    def SetCurrentTimeline(self, t):
        self.definida = t

    def RefreshLUTList(self):
        pass


def test_apply_recebe_a_copia_e_responde_uma_vez(monkeypatch):
    tl = ApplyTl("X")
    proj = ApplyProj(tl)
    applier, respostas = _apply_setup(monkeypatch, tl, proj)
    visto = {}

    def falso_apply(copia, acoes, comps, *a, **k):
        visto["alvo"] = copia
        return {"transitions": 0, "effects": 1, "fallbacks": 0, "failed": [], "by_name": {"PFX Tremor": 1}, "look": None}
    monkeypatch.setattr(applier, "apply", falso_apply)
    bridge._handle_finishing_apply(7, {"seed": 3})
    assert visto["alvo"] is tl.copia and visto["alvo"] is not tl
    assert proj.definida is tl.copia
    assert tl.itens_tocados == [] and tl.nome == "X"
    assert len(respostas) == 1 and "error" not in respostas[0]
    r = respostas[0]["result"]
    assert r["timeline"] == "X" and r["copy"] == "X · Acabamento" and r["seed"] == 3


def test_apply_erro_ao_duplicar_responde_um_unico_erro(monkeypatch):
    tl = ApplyTl("X", duplicar=False)
    proj = ApplyProj(tl)
    applier, respostas = _apply_setup(monkeypatch, tl, proj)
    chamado = []
    monkeypatch.setattr(applier, "apply", lambda *a, **k: chamado.append(1))
    bridge._handle_finishing_apply(8, {})
    assert chamado == []
    assert len(respostas) == 1 and respostas[0]["error"]["code"] == -1
    assert "duplicar" in respostas[0]["error"]["message"]
