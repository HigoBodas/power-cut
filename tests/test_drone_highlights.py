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
    def __init__(self, faixas, nome="drone", fps="30"):
        self.faixas, self.nome, self.fps = faixas, nome, fps

    def GetSetting(self, k): return self.fps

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


@pytest.mark.parametrize("fps_clipe", ["23.976", "59.94"])
def test_duracao_usa_fps_da_timeline_e_inicio_o_do_clipe(fps_clipe):
    fc = float(fps_clipe)
    tl = Tl([[It("DJI_1", "/x/a.MP4", 0, left=int(fc * 10), dur=300, fps=fps_clipe)]], fps="29.97")
    c = dh.ler_clipes(tl)[0]
    assert c["dur_s"] == pytest.approx(300 / 29.97)      # 10,01 s, não 300/fc
    assert c["ini_s"] == pytest.approx(int(fc * 10) / fc)
    cena = {"item": c["item"], "inicio_s": 5.0, "dur_s": 4, "especial": False}
    info = dh.infos_de_cenas([cena], 29.97)[0]
    usado = round(300 / 29.97 * fc)
    assert info["startFrame"] == int(fc * 10) + round(5.0 * fc)
    assert info["endFrame"] == info["startFrame"] + round(4 * fc) - 1
    assert info["endFrame"] <= int(fc * 10) + usado - 1
    # cena que passaria do trecho usado é cortada no limite
    longa = dict(cena, inicio_s=9.0, dur_s=6)
    assert dh.infos_de_cenas([longa], 29.97)[0]["endFrame"] <= int(fc * 10) + usado - 1


def test_janelas_inclui_ultima_posicao_valida():
    # 28 amostras: início 12 é o único que cabe (12+16 = 28 <= 28-12? não); com 40: 12 + 16 + 12 = 40 cabe
    assert [j["inicio_s"] for j in dh.janelas(_med(40))] == [3.0]
    assert dh.janelas(_med(39)) == []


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


# ── ferramentas, timeouts, cache ────────────────────────────────────

def test_achar_ferramenta_ausente_da_erro_em_portugues(monkeypatch):
    from hypecut import ferramentas
    monkeypatch.setattr(ferramentas.shutil, "which", lambda n: None)
    monkeypatch.setattr(ferramentas.os.path, "isfile", lambda p: False)
    with pytest.raises(RuntimeError, match="ffmpeg não encontrado — instale com brew install ffmpeg"):
        ferramentas.achar("ffmpeg")


def test_achar_usa_pastas_conhecidas(monkeypatch):
    from hypecut import ferramentas
    monkeypatch.setattr(ferramentas.shutil, "which", lambda n: None)
    monkeypatch.setattr(ferramentas.os.path, "isfile", lambda p: p == "/opt/homebrew/bin/ffprobe")
    monkeypatch.setattr(ferramentas.os, "access", lambda p, m: True)
    assert ferramentas.achar("ffprobe") == "/opt/homebrew/bin/ffprobe"


def test_ffmpeg_ausente_aparece_como_erro_e_nao_como_sem_trechos(monkeypatch):
    dh._CACHE_MEDIDAS.clear()
    def sem(nome):
        raise RuntimeError("ffmpeg não encontrado — instale com brew install ffmpeg")
    monkeypatch.setattr(dh.ferramentas, "achar", sem)
    clipes = [{"item": 0, "nome": "a", "caminho": "/x/a.mp4", "ini_s": 0, "dur_s": 60}]
    with pytest.raises(RuntimeError, match="ffmpeg não encontrado"):
        dh.planejar(clipes, 30, 4)
    dh._CACHE_MEDIDAS.clear()


def test_falha_nao_entra_no_cache_e_vira_aviso(monkeypatch):
    dh._CACHE_MEDIDAS.clear()
    chamadas = []
    monkeypatch.setattr(dh, "medir_clipe", lambda c, i, d: chamadas.append(c) or (None if c == "ruim" else _med(int(d * 4))))
    clipes = [{"item": 0, "nome": "A", "caminho": "ruim", "ini_s": 0, "dur_s": 60},
              {"item": 1, "nome": "B", "caminho": "bom", "ini_s": 0, "dur_s": 60}]
    avisos = []
    dh.planejar(clipes, 30, 4, avisos=avisos)
    assert any("A" in a for a in avisos) and len(avisos) == 1
    dh.planejar(clipes, 30, 4)
    assert chamadas.count("ruim") == 2  # falha não foi guardada
    dh._CACHE_MEDIDAS.clear()


def test_timeout_pula_o_clipe(monkeypatch):
    import subprocess
    monkeypatch.setattr(dh, "_dimensoes", lambda c: (320, 180))
    monkeypatch.setattr(dh.ferramentas, "achar", lambda n: n)
    vistos = {}

    def lento(cmd, **k):
        vistos["timeout"] = k.get("timeout")
        raise subprocess.TimeoutExpired(cmd, k.get("timeout"))
    monkeypatch.setattr(dh.subprocess, "run", lento)
    assert dh.medir_clipe("/x/a.mp4", 0, 100) is None
    assert vistos["timeout"] == 400  # max(60, 4 * dur)
    assert dh.medir_clipe("/x/a.mp4", 0, 5) is None and vistos["timeout"] == 60


def test_cache_inclui_mtime(monkeypatch, tmp_path):
    dh._CACHE_MEDIDAS.clear()
    f = tmp_path / "a.mp4"
    f.write_bytes(b"x")
    n = []
    monkeypatch.setattr(dh, "medir_clipe", lambda c, i, d: n.append(1) or _med(int(d * 4)))
    cl = [{"item": 0, "nome": "a", "caminho": str(f), "ini_s": 0, "dur_s": 60}]
    dh.planejar(cl, 30, 4)
    dh.planejar(cl, 30, 4)
    assert len(n) == 1
    import os
    os.utime(f, (1, 1))
    dh.planejar(cl, 30, 4)
    assert len(n) == 2
    assert dh._CACHE_MAX >= 2000
    dh._CACHE_MEDIDAS.clear()


# ── medição real (só com ffmpeg) ────────────────────────────────────

import shutil
import subprocess as _sp

_tem_ffmpeg = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


@pytest.mark.skipif(not _tem_ffmpeg, reason="sem ffmpeg")
def test_medir_clipe_real_com_e_sem_rotacao(tmp_path):
    base = tmp_path / "t.mp4"
    _sp.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=3",
             "-pix_fmt", "yuv420p", str(base)], check=True)
    assert dh._dimensoes(str(base)) == (320, 180)
    m = dh.medir_clipe(str(base), 0, 3)
    assert m is not None and 10 <= len(m["brilho"]) <= 13 and m["brilho"].mean() > 10
    rot = tmp_path / "r.mp4"
    _sp.run(["ffmpeg", "-v", "error", "-i", str(base), "-c", "copy", "-metadata:s:v", "rotate=90", str(rot)], check=True)
    dim = dh._dimensoes(str(rot))
    assert dim in ((180, 320), (320, 180))  # depende de o ffprobe expor a rotação
    assert dh.medir_clipe(str(rot), 0, 3) is not None


# ── rodada 2: variedade e final sem estourar ────────────────────────

def test_variedade_uma_janela_por_clipe_antes_da_segunda():
    js = {i: [_jan(t, 3.0 + i * 0.01 - t * 0.001) for t in (3, 12, 21)] for i in range(7)}
    # clipe 6 vira o final (pico), sobram 6 clipes para 6 cenas
    js[6] = [_jan(30, 1.0, pico=50.0)]
    cenas = dh.escolher_cenas(js, _clipes(7), duration=6 + 6 * 4, shot=4)
    regulares = [c for c in cenas if not c["especial"]]
    assert len(regulares) == 6
    assert sorted(c["clip_index"] for c in regulares) == [0, 1, 2, 3, 4, 5]


def test_segunda_rodada_so_depois_da_primeira_e_max_3():
    js = {0: [_jan(t, 4.0 - t * 0.01) for t in (3, 12, 21, 30, 39)], 1: [_jan(3, 1.0)]}
    cenas = dh.escolher_cenas(js, _clipes(2), duration=60, shot=4)
    assert sum(1 for c in cenas if c["clip_index"] == 0 and not c["especial"]) <= 3


def test_final_ignora_janela_estourada():
    def j(ini, pico, mx):
        return dict(_jan(ini, 2.0, pico), brilho_max=mx)
    # forma dos dados reais do DJI_0271: pico / máximo por janela
    js = {0: [j(50, 50, 81), j(60, 88, 116), j(64, 90, 120), j(66, 135, 164), j(72, 173, 205), _jan(5, 3.0)]}
    cenas = dh.escolher_cenas(js, _clipes(1), 30, 4)
    ult = cenas[-1]
    assert ult["especial"] and ult["inicio_s"] == 64  # maior pico entre os que não estouram (≤ 140)
    assert dh.BRILHO_MAX_ESPECIAL == 140 and dh.PICO_MIN == 25


def test_janelas_traz_brilho_max():
    b = np.full(120, 40.0)
    b[50] = 90.0
    j = dh.janelas({"brilho": b, "nitidez": np.full(120, 500.0), "dx": np.full(120, 1.0), "dy": np.zeros(120)})
    assert max(x["brilho_max"] for x in j) == 90.0
