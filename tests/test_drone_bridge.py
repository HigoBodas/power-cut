from types import SimpleNamespace

import pytest

import bridge
from hypecut import drone_highlights as dh
from tests.test_drone_highlights import It, Tl


def test_nome_base_acabamento_nao_volta_de_highlights():
    assert bridge._nome_base("X · Highlights") is None
    assert bridge._nome_base("X · Acabamento 2") == "X"
    suf = bridge.SUFIXOS_DRONE
    assert bridge._nome_base("X · Highlights 3", suf) == "X"
    assert bridge._nome_base("X · Acabamento", suf) == "X"
    assert bridge._nome_base("X", suf) is None


def test_acabamento_fica_na_copia_de_highlights(monkeypatch):
    from hypecut import resolve_connector as rc
    from tests.test_finishing_bridge import FakeProj
    proj = FakeProj(["X", "X · Highlights"], "X · Highlights")
    monkeypatch.setattr(rc, "get_resolve_app", lambda: None)
    monkeypatch.setattr(rc, "get_current_project", lambda app: proj)
    assert bridge._timeline_atual({})[1].nome == "X · Highlights"
    assert bridge._timeline_atual({}, bridge.SUFIXOS_DRONE)[1].nome == "X"


class TlBase(Tl):
    """Timeline original: duplica com nome livre; a cópia é uma timeline com itens para apagar."""

    def __init__(self, faixas, nome="drone", ocupados=(), duplicar=True):
        super().__init__(faixas, nome)
        self.ocupados, self.duplicar_ok = set(ocupados), duplicar
        self.copia = None
        self.apagados = []

    def DeleteClips(self, itens, ripple):
        self.apagados.append(list(itens))
        return True

    def DuplicateTimeline(self, nome):
        if not self.duplicar_ok or nome in self.ocupados:
            return None
        self.copia = Copia(nome, [list(f) for f in self.faixas])
        return self.copia

    def GetSetting(self, k): return "30"
    def GetUniqueId(self): return "uid"


class Copia(Tl):
    def __init__(self, nome, faixas):
        super().__init__(faixas, nome)
        self.apagados = []
        self.audio = [[It("a", "x", 0, tipo="audio")]]
        self.looks = []

    def GetTrackCount(self, k): return len(self.faixas) if k == "video" else len(self.audio)
    def GetItemListInTrack(self, k, i): return self.faixas[i - 1] if k == "video" else self.audio[i - 1]

    def DeleteClips(self, itens, ripple):
        self.apagados.append((list(itens), ripple))
        self.faixas = [[] for _ in self.faixas]
        self.audio = [[] for _ in self.audio]
        return True


class Pool:
    def __init__(self, proj): self.proj, self.infos, self.falha = proj, None, False

    def DeleteTimelines(self, tls):
        self.proj.apagadas += tls
        return True

    def AppendToTimeline(self, infos):
        self.infos = infos
        if self.falha:
            return []
        itens = []
        for _ in infos:
            it = LookItem()
            itens.append(it)
        self.proj.atual.faixas[0].extend(itens)
        return itens


class LookItem:
    def __init__(self): self.luts = []
    def GetCurrentVersion(self): return {"versionType": 0}
    def SetLUT(self, n, caminho):
        self.luts.append(caminho)
        return True
    def GetType(self): return "video"


class Proj:
    def __init__(self, tl):
        self.tl, self.definida, self.pool = tl, None, None
        self.atual = tl
        self.luts_atualizadas = 0
        self.troca_ok = True
        self.apagadas = []

    def GetTimelineCount(self): return 1
    def GetTimelineByIndex(self, i): return self.tl
    def GetCurrentTimeline(self): return self.atual
    def SetCurrentTimeline(self, t):
        self.definida = t
        if self.troca_ok:
            self.atual = t
        return self.troca_ok
    def GetMediaPool(self):
        if self.pool is None:
            self.pool = Pool(self)
        return self.pool
    def RefreshLUTList(self): self.luts_atualizadas += 1


def _setup(monkeypatch, tl, proj):
    from hypecut import resolve_connector as rc
    from powerfx import instalar
    monkeypatch.setattr(rc, "get_resolve_app", lambda: None)
    monkeypatch.setattr(rc, "get_current_project", lambda app: proj)
    respostas, progressos = [], []
    monkeypatch.setattr(bridge, "_respond", lambda rid, **k: respostas.append(k))
    monkeypatch.setattr(bridge, "_progress", lambda rid, stage, pct, st, *a, **k: progressos.append((stage, pct, st)))
    luts = []
    monkeypatch.setattr(instalar, "instalar_luts", lambda: luts.append(1))
    cena = {"clip_index": 0, "item": tl.faixas[0][0], "inicio_s": 5.0, "dur_s": 4, "nota": 3.0, "especial": False}
    cena2 = dict(cena, inicio_s=20.0, dur_s=6, especial=True)
    monkeypatch.setattr(dh, "planejar", lambda clipes, d, s, progresso=None, avisos=None: (progresso and progresso(1, 1, "DJI_1")) or [cena, cena2])
    return respostas, progressos, luts


def _tl(**k):
    return TlBase([[It("DJI_1", "/x/DJI_1.MP4", 0, left=60, dur=900, fps="30")]], **k)


def test_drone_plan_resume(monkeypatch):
    tl = _tl()
    respostas, progressos, _ = _setup(monkeypatch, tl, Proj(tl))
    bridge._handle_drone_plan(5, {"duration": 60, "shot": 4})
    assert len(respostas) == 1 and "error" not in respostas[0]
    r = respostas[0]["result"]
    assert r["timeline"] == "drone" and r["drone_clips"] == 1 and r["scenes"] == 2 and r["seconds"] == 10
    assert any(s == "drone" and "Analisando DJI_1 (1/1)" in t for s, _, t in progressos)


def test_drone_apply_monta_na_copia_e_original_intacta(monkeypatch):
    tl = _tl()
    proj = Proj(tl)
    respostas, progressos, luts = _setup(monkeypatch, tl, proj)
    bridge._handle_drone_apply(9, {"duration": 60, "shot": 4})
    assert len(respostas) == 1 and "error" not in respostas[0]
    r = respostas[0]["result"]
    assert r["copy"] == "drone · Highlights" and r["timeline"] == "drone" and r["scenes"] == 2
    copia = tl.copia
    assert proj.definida is copia
    assert copia.apagados and copia.apagados[0][1] is False
    assert tl.apagados == [] and len(tl.faixas[0]) == 1  # original intacta
    infos = proj.pool.infos
    assert infos[0]["startFrame"] == 60 + 150 and infos[0]["endFrame"] == 60 + 150 + 120 - 1
    assert infos[1]["startFrame"] == 60 + 600 and infos[1]["endFrame"] == 60 + 600 + 180 - 1
    assert all(i["mediaType"] == 1 for i in infos)
    assert luts == []  # sem look


def test_drone_apply_nome_livre_e_look(monkeypatch):
    tl = _tl(ocupados={"drone · Highlights", "drone · Highlights 2"})
    proj = Proj(tl)
    respostas, _, luts = _setup(monkeypatch, tl, proj)
    bridge._handle_drone_apply(1, {"look": True})
    r = respostas[0]["result"]
    assert r["copy"] == "drone · Highlights 3" and r["look"] == "PFX Cinema Frio"
    assert luts == [1] and proj.luts_atualizadas == 1
    assert all(it.luts == ["PowerCut/PFX Cinema Frio.cube"] for it in tl.copia.faixas[0])


def test_drone_apply_erro_de_duplicacao_responde_um_erro(monkeypatch):
    tl = _tl(duplicar=False)
    proj = Proj(tl)
    respostas, _, _ = _setup(monkeypatch, tl, proj)
    bridge._handle_drone_apply(2, {})
    assert len(respostas) == 1 and "error" in respostas[0]
    assert "duplicar" in respostas[0]["error"]["message"]
    assert tl.apagados == [] and len(tl.faixas[0]) == 1


def test_drone_apply_parte_de_copia_aberta_usa_original(monkeypatch):
    tl = _tl()
    proj = Proj(tl)
    respostas, _, _ = _setup(monkeypatch, tl, proj)
    tl_copia = Tl([[]], nome="drone · Highlights")
    proj.atual = tl_copia
    bridge._handle_drone_apply(3, {"source": "drone"})
    assert respostas[0]["result"]["timeline"] == "drone"


def test_parametros_invalidos_viram_padrao():
    assert bridge._params_drone({"duration": 45, "shot": 9}) == (60, 4)
    assert bridge._params_drone({"duration": "90", "shot": "5"}) == (90, 5)


def test_troca_de_timeline_falha_nao_toca_na_original(monkeypatch):
    tl = _tl()
    proj = Proj(tl)
    proj.troca_ok = False
    respostas, _, _ = _setup(monkeypatch, tl, proj)
    bridge._handle_drone_apply(4, {})
    assert len(respostas) == 1 and "error" in respostas[0]
    assert "Não consegui abrir a cópia; nada foi alterado na original." in respostas[0]["error"]["message"]
    assert proj.pool is None or proj.pool.infos is None
    assert tl.apagados == [] and len(tl.faixas[0]) == 1 and tl.copia.apagados == []


def test_falha_ao_montar_apaga_a_copia_orfa(monkeypatch):
    tl = _tl()
    proj = Proj(tl)
    proj.GetMediaPool().falha = True
    respostas, _, _ = _setup(monkeypatch, tl, proj)
    bridge._handle_drone_apply(5, {})
    assert len(respostas) == 1 and "error" in respostas[0]
    assert proj.apagadas == [tl.copia]
    assert "cópia" in respostas[0]["error"]["message"]
    assert len(tl.faixas[0]) == 1


def test_avisos_de_clipes_pulados_chegam_ao_resultado(monkeypatch):
    tl = _tl()
    proj = Proj(tl)
    respostas, _, _ = _setup(monkeypatch, tl, proj)
    cena = {"clip_index": 0, "item": tl.faixas[0][0], "inicio_s": 5.0, "dur_s": 4, "nota": 3.0, "especial": False}

    def plan(clipes, d, s, progresso=None, avisos=None):
        avisos.append("Não consegui ler DJI_9; pulei.")
        return [cena]
    monkeypatch.setattr(dh, "planejar", plan)
    bridge._handle_drone_apply(6, {})
    assert respostas[0]["result"]["avisos"] == ["Não consegui ler DJI_9; pulei."]
