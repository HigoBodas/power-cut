import numpy as np
import pytest

from hypecut import drone_highlights as dh


def _ruido(seed, h=64, w=48):
    return np.random.RandomState(seed).randint(0, 256, (h, w)).astype(np.uint8)


# ── medição ──────────────────────────────────────────────────────────

def test_medir_frames_deslocamento_brilho_e_nitidez():
    base = _ruido(1, 64, 96)
    quadros = [np.roll(base, 3 * k, axis=1) for k in range(5)]
    m = dh.medir_frames(quadros)
    assert len(m["dx"]) == 5 and m["dx"][0] == 0 and m["dy"][0] == 0
    assert np.allclose(np.abs(m["dx"][1:]), 3, atol=0.3)
    assert len(set(np.sign(m["dx"][1:]))) == 1  # sempre para o mesmo lado
    assert np.allclose(m["dy"], 0, atol=0.3)
    assert m["nitidez"][0] > 1000  # ruído é muito nítido
    plano = [np.full((64, 96), 100, np.uint8)] * 3
    mp = dh.medir_frames(plano)
    assert mp["brilho"][0] == pytest.approx(100) and mp["nitidez"][0] == pytest.approx(0)


def test_medir_frames_vazio():
    m = dh.medir_frames([])
    assert len(m["brilho"]) == 0


# ── janelas ──────────────────────────────────────────────────────────

def _med(n, brilho=60.0, nit=500.0, dx=1.0, dy=0.0):
    f = lambda v: np.full(n, v, float) if np.isscalar(v) else np.asarray(v, float)
    return {"brilho": f(brilho), "nitidez": f(nit), "dx": f(dx), "dy": f(dy)}


def test_janelas_pula_3s_nas_pontas_e_tem_4s():
    m = _med(4 * 30)  # 30 s
    js = dh.janelas(m)
    assert js and min(j["inicio_s"] for j in js) == 3.0
    assert max(j["inicio_s"] for j in js) + 4 <= 27.0 + 1e-9
    assert dh.janelas(_med(4 * 9)) == []  # curto demais


def test_janelas_descarta_escuro_e_rapido():
    assert dh.janelas(_med(120, brilho=10)) == []
    assert dh.janelas(_med(120, dx=7.0)) == []  # velocidade 7 > 6


def test_nota_tremor_pesa():
    suave = dh.janelas(_med(120))[0]
    tremido = dh.janelas(_med(120, dx=[1, 4] * 60))[0]
    assert suave["tremor"] < tremido["tremor"]
    assert suave["nota"] > tremido["nota"]


def test_nota_formula():
    j = dh.janelas(_med(120, brilho=70, nit=400, dx=2.0))[0]
    # brilho 1 + nitidez 1 + 1,5*(1-0) + 0,8*1
    assert j["nota"] == pytest.approx(1 + 1 + 1.5 + 0.8, abs=1e-6)


# ── escolha ──────────────────────────────────────────────────────────

def _jan(ini, nota, pico=0.0):
    return {"inicio_s": ini, "nota": nota, "pico": pico, "brilho": 50, "nitidez": 300, "vel": 1, "tremor": 0.1}


def _clipes(n):
    return [{"item": f"item{i}", "nome": f"DJI_{i}"} for i in range(n)]


def test_escolha_limita_3_por_clipe_e_8s_de_distancia():
    js = {0: [_jan(t, 3.0 - t * 0.01) for t in np.arange(3, 60, 0.5)]}
    cenas = dh.escolher_cenas(js, _clipes(1), duration=60, shot=4)
    regulares = [c for c in cenas if not c["especial"]]
    assert len(regulares) <= 3
    inicios = sorted(c["inicio_s"] for c in cenas)
    assert all(b - a >= 8 for a, b in zip(inicios, inicios[1:]))


def test_quantidade_segue_duracao_e_cena():
    js = {i: [_jan(t, 3.0) for t in (3, 12, 21)] for i in range(30)}
    c60 = dh.escolher_cenas(js, _clipes(30), 60, 4)
    c30 = dh.escolher_cenas(js, _clipes(30), 30, 5)
    total = lambda cs: sum(c["dur_s"] for c in cs)
    assert 56 <= total(c60) <= 68 and 24 <= total(c30) <= 36


def test_final_especial_usa_maior_pico_de_luz():
    js = {0: [_jan(3, 2.0), _jan(12, 3.0), _jan(21, 2.5, pico=40.0)], 1: [_jan(5, 2.8)]}
    cenas = dh.escolher_cenas(js, _clipes(2), 30, 5)
    ult = cenas[-1]
    assert ult["especial"] and ult["clip_index"] == 0 and ult["inicio_s"] == 21 and ult["dur_s"] == 6
    assert sum(1 for c in cenas if (c["clip_index"], c["inicio_s"]) == (0, 21)) == 1  # não repete


def test_final_sem_pico_usa_melhor_nota():
    js = {0: [_jan(3, 2.0, 10), _jan(12, 3.9, 24.9)], 1: [_jan(5, 2.8)]}
    cenas = dh.escolher_cenas(js, _clipes(2), 30, 5)
    assert cenas[-1]["especial"] and cenas[-1]["inicio_s"] == 12 and cenas[-1]["clip_index"] == 0


def test_ordem_e_da_timeline_e_final_por_ultimo():
    js = {2: [_jan(30, 2.0), _jan(3, 2.1)], 0: [_jan(20, 2.2), _jan(40, 2.3)], 1: [_jan(10, 5.0, 50.0)]}
    cenas = dh.escolher_cenas(js, _clipes(3), 60, 4)
    assert cenas[-1]["especial"] and cenas[-1]["clip_index"] == 1
    corpo = [(c["clip_index"], c["inicio_s"]) for c in cenas[:-1]]
    assert corpo == sorted(corpo)
    assert set(cenas[0]) >= {"clip_index", "item", "inicio_s", "dur_s", "nota", "especial"}


def test_sem_janelas_da_erro_em_portugues():
    with pytest.raises(RuntimeError, match="Não encontrei"):
        dh.escolher_cenas({0: []}, _clipes(1), 60, 4)


# ── clipes da timeline e planejamento ───────────────────────────────

class It:
    def __init__(self, nome, caminho, start, left=0, dur=900, fps="30", tipo="video", mpi=True):
        self.nome, self.caminho, self.start, self.left, self.dur, self.fps = nome, caminho, start, left, dur, fps
        self.tipo, self._mpi = tipo, mpi

    def GetName(self): return self.nome
    def GetType(self): return self.tipo
    def GetStart(self): return self.start
    def GetLeftOffset(self): return self.left
    def GetDuration(self): return self.dur
    def GetMediaPoolItem(self):
        if not self._mpi:
            return None
        return self

    def GetClipProperty(self, k=None):
        if k == "FPS":
            return self.fps
        return {"File Path": self.caminho, "FPS": self.fps}


class Tl:
    def __init__(self, faixas, nome="drone"):
        self.faixas, self.nome = faixas, nome

    def GetName(self): return self.nome
    def GetTrackCount(self, k): return len(self.faixas) if k == "video" else 0
    def GetItemListInTrack(self, k, i): return self.faixas[i - 1] if k == "video" else []


def test_ler_clipes_ordem_trecho_e_filtro_drone():
    tl = Tl([[It("b", "/x/b.mp4", 200), It("DJI_1", "/x/DJI_1.MP4", 100, left=60, dur=300)],
             [It("DJI_2", "/x/DJI_2.MP4", 50), It("t", "", 10, tipo="transition"), It("g", "", 0, mpi=False)]])
    todos = dh.ler_clipes(tl, so_drone=False)
    assert [c["nome"] for c in todos] == ["DJI_2", "DJI_1", "b"]
    drones = dh.ler_clipes(tl)
    assert [c["nome"] for c in drones] == ["DJI_2", "DJI_1"]
    c = drones[1]
    assert c["ini_s"] == pytest.approx(2.0) and c["dur_s"] == pytest.approx(10.0) and c["caminho"] == "/x/DJI_1.MP4"


def test_ler_clipes_sem_drone_usa_todos():
    tl = Tl([[It("a", "/x/a.mp4", 0), It("b", "/x/b.mp4", 5)]])
    assert [c["nome"] for c in dh.ler_clipes(tl)] == ["a", "b"]


def test_planejar_usa_cache_e_avisa_progresso(monkeypatch):
    dh._CACHE_MEDIDAS.clear()
    chamadas = []

    def falso(caminho, ini, dur):
        chamadas.append(caminho)
        return _med(int(dur * 4))

    monkeypatch.setattr(dh, "medir_clipe", falso)
    clipes = [{"item": i, "nome": f"DJI_{i}", "caminho": f"/x/{i}.mp4", "ini_s": 0.0, "dur_s": 60.0} for i in range(3)]
    msgs = []
    cenas = dh.planejar(clipes, 60, 4, progresso=lambda k, n, nome: msgs.append((k, n, nome)))
    assert cenas and msgs == [(1, 3, "DJI_0"), (2, 3, "DJI_1"), (3, 3, "DJI_2")]
    dh.planejar(clipes, 30, 3)
    assert len(chamadas) == 3  # segunda vez veio do cache
    dh._CACHE_MEDIDAS.clear()


def test_planejar_pula_clipe_que_falha(monkeypatch):
    dh._CACHE_MEDIDAS.clear()
    monkeypatch.setattr(dh, "medir_clipe", lambda c, i, d: None if c == "ruim" else _med(int(d * 4)))
    clipes = [{"item": 0, "nome": "a", "caminho": "ruim", "ini_s": 0, "dur_s": 60},
              {"item": 1, "nome": "b", "caminho": "bom", "ini_s": 0, "dur_s": 60}]
    cenas = dh.planejar(clipes, 30, 4)
    assert {c["clip_index"] for c in cenas} == {1}
    dh._CACHE_MEDIDAS.clear()
