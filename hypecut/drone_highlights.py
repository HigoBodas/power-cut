"""Highlights de drone: mede os clipes, acha as melhores janelas e monta uma cópia da timeline.

Tudo aqui é testável sem o Resolve: a medição recebe quadros (arrays), a pontuação e a
escolha recebem números, e a montagem só fala com a API do Resolve por objetos passados.
"""
from __future__ import annotations

import json
import os
import subprocess

import cv2
import numpy as np

from hypecut import ferramentas
from hypecut.scoring.base import is_drone_clip

FPS_AMOSTRA = 4          # amostras por segundo
JANELA = 16              # 4 s a 4 fps
PASSO = 2                # 0,5 s
PULO = 12                # 3 s do começo e do fim (decolagem/pouso)
LADO_MAIOR = 320
BRILHO_MIN = 18.0
VEL_MAX = 6.0
MAX_POR_CLIPE = 3
DISTANCIA_MIN_S = 8.0
ESPECIAL_S = 6
PICO_MIN = 25.0
BRILHO_MAX_ESPECIAL = 140.0  # acima disso o quadro estoura (branco chapado)
LOOK = "PFX Cinema Frio"

_CACHE_MEDIDAS: dict = {}
_CACHE_MAX = 2000


# ── medição ──────────────────────────────────────────────────────────

def medir_frames(quadros) -> dict:
    """Quadros em cinza -> brilho, nitidez (variância do Laplaciano) e deslocamento global dx,dy."""
    brilho, nit, dxs, dys = [], [], [], []
    anterior = None
    for g in quadros:
        brilho.append(float(g.mean()))
        nit.append(float(cv2.Laplacian(g, cv2.CV_64F).var()))
        dx = dy = 0.0
        if anterior is not None:
            (dx, dy), _ = cv2.phaseCorrelate(anterior.astype(np.float32), g.astype(np.float32))
        dxs.append(float(dx))
        dys.append(float(dy))
        anterior = g
    return {"brilho": np.array(brilho), "nitidez": np.array(nit), "dx": np.array(dxs), "dy": np.array(dys)}


def _dimensoes(caminho):
    """(largura, altura) já com a rotação aplicada, ou None."""
    sonda = ferramentas.achar("ffprobe")  # ausente: erro claro, não "sem trechos"
    try:
        saida = subprocess.run(
            [sonda, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_tags=rotate:stream_side_data=rotation", "-of", "json", caminho],
            capture_output=True, timeout=60).stdout
        s = json.loads(saida)["streams"][0]
        w, h = int(s["width"]), int(s["height"])
        rot = s.get("tags", {}).get("rotate")
        for sd in s.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = sd["rotation"]
        if rot is not None and abs(int(float(rot))) % 180 == 90:
            w, h = h, w
        return w, h
    except Exception:
        return None


def medir_clipe(caminho, ini_s, dur_s):
    """Mede só o trecho usado (ffmpeg a 4 fps, cinza, lado maior 320). None se não der para ler."""
    dim = _dimensoes(caminho)
    if not dim or dur_s <= 0:
        return None
    w, h = dim
    k = LADO_MAIOR / max(w, h)
    W, H = max(2, int(round(w * k / 2)) * 2), max(2, int(round(h * k / 2)) * 2)
    cmd = [ferramentas.achar("ffmpeg"), "-v", "error", "-ss", f"{ini_s:.3f}", "-t", f"{dur_s:.3f}", "-i", caminho,
           "-vf", f"fps={FPS_AMOSTRA},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True, timeout=max(60, int(4 * dur_s))).stdout
    except Exception:  # inclui TimeoutExpired: o clipe é pulado
        return None
    n = len(raw) // (W * H)
    if n < 2:
        return None
    quadros = np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W)
    return medir_frames(list(quadros))


# ── janelas e nota ───────────────────────────────────────────────────

def janelas(m) -> list:
    """Janelas de 4 s (passo 0,5 s), sem os 3 s das pontas, já filtradas e com nota."""
    b, s, dx, dy = m["brilho"], m["nitidez"], m["dx"], m["dy"]
    vel = np.hypot(dx, dy)
    saida = []
    for i in range(PULO, len(b) - JANELA - PULO + 1, PASSO):
        w = slice(i, i + JANELA)
        bm = float(b[w].mean())
        v = vel[w]
        vm = float(v.mean())
        if bm < BRILHO_MIN or vm > VEL_MAX:
            continue
        sm = float(np.median(s[w]))
        tremor = float(np.abs(np.diff(v)).mean() + np.std(np.diff(dx[w])) + np.std(np.diff(dy[w])))
        nota = (min(bm, 70) / 70 + min(sm / 400, 1) + 1.5 * (1 - min(tremor / 1.5, 1)) + 0.8 * min(vm, 2) / 2)
        pico = float(b[w].max() - np.median(b[w]))
        saida.append({"inicio_s": i / FPS_AMOSTRA, "brilho": bm, "nitidez": sm, "vel": vm,
                      "tremor": tremor, "nota": float(nota), "pico": pico,
                      "brilho_max": float(b[w].max())})
    return saida


# ── escolha ──────────────────────────────────────────────────────────

def escolher_cenas(js_por_clipe: dict, clipes: list, duration: int, shot: int) -> list:
    """Cenas na ordem da história (clipes na ordem da timeline, tempo dentro do clipe); o final por último."""
    todas = [(ci, j) for ci, js in js_por_clipe.items() for j in js]
    if not todas:
        raise RuntimeError("Não encontrei trechos bons nos clipes (muito escuros, tremidos ou curtos).")
    # Final: maior pico de luz (fogos/flash) entre as janelas que não estouram; sem nenhuma, a melhor nota.
    boas = [t for t in todas if t[1]["pico"] >= PICO_MIN and t[1].get("brilho_max", 0.0) <= BRILHO_MAX_ESPECIAL]
    ci_e, j_e = max(boas, key=lambda t: t[1]["pico"]) if boas else max(todas, key=lambda t: t[1]["nota"])
    escolhidas = [(ci_e, j_e)]
    por_clipe = {ci_e: 1}
    n_regulares = max(0, int(round((duration - ESPECIAL_S) / shot)))
    ordenadas = {ci: sorted(js, key=lambda j: j["nota"], reverse=True) for ci, js in js_por_clipe.items()}

    def livre(ci, j):
        return (j is not j_e and por_clipe.get(ci, 0) < MAX_POR_CLIPE and
                not any(ci == c2 and abs(j["inicio_s"] - j2["inicio_s"]) < DISTANCIA_MIN_S for c2, j2 in escolhidas))

    # Em rodadas: 1ª = melhor janela de cada clipe, 2ª = a segunda melhor, 3ª = a terceira (variedade).
    for _ in range(MAX_POR_CLIPE):
        candidatos = []
        for ci, js in ordenadas.items():
            j = next((j for j in js if livre(ci, j)), None)
            if j is not None:
                candidatos.append((j["nota"], ci))
        for _, ci in sorted(candidatos, reverse=True):
            if len(escolhidas) - 1 >= n_regulares:
                break
            j = next((j for j in ordenadas[ci] if livre(ci, j)), None)
            if j is not None:
                escolhidas.append((ci, j))
                por_clipe[ci] = por_clipe.get(ci, 0) + 1
    corpo = sorted(escolhidas[1:], key=lambda t: (t[0], t[1]["inicio_s"]))
    ordem = corpo + [escolhidas[0]]
    return [{"clip_index": ci, "item": clipes[ci]["item"], "inicio_s": j["inicio_s"],
             "dur_s": ESPECIAL_S if k == len(ordem) - 1 else shot, "nota": j["nota"],
             "especial": k == len(ordem) - 1} for k, (ci, j) in enumerate(ordem)]


# ── clipes da timeline ───────────────────────────────────────────────

def ler_clipes(timeline, so_drone=True) -> list:
    """Itens de vídeo de todas as faixas, na ordem da timeline. Com clipes de drone usa só eles."""
    brutos = []
    try:
        fps_tl = float(timeline.GetSetting("timelineFrameRate") or 0) or 24.0
    except Exception:
        fps_tl = 24.0
    try:
        n_faixas = int(timeline.GetTrackCount("video") or 1)
    except Exception:
        n_faixas = 1
    for t in range(1, n_faixas + 1):
        for item in timeline.GetItemListInTrack("video", t) or []:
            if item.GetType() == "transition":
                continue
            mpi = item.GetMediaPoolItem()
            if mpi is None:
                continue
            props = mpi.GetClipProperty() or {}
            caminho = props.get("File Path", "") if isinstance(props, dict) else ""
            try:
                fps = float(mpi.GetClipProperty("FPS") or 0) or 30.0
            except Exception:
                fps = 30.0
            nome = item.GetName() or os.path.basename(caminho)
            brutos.append((item.GetStart(), t, {
                "item": item, "nome": nome, "caminho": caminho,
                "ini_s": item.GetLeftOffset() / fps, "dur_s": item.GetDuration() / fps_tl,
                "drone": is_drone_clip(nome) or is_drone_clip(os.path.basename(caminho))}))
    brutos.sort(key=lambda t: (t[0], t[1]))
    clipes = [b[2] for b in brutos]
    drones = [c for c in clipes if c["drone"]]
    return drones if (so_drone and drones) else clipes


def planejar(clipes: list, duration: int, shot: int, progresso=None, avisos=None) -> list:
    """Mede (com cache por arquivo+trecho), pontua e escolhe as cenas."""
    js = {}
    for k, c in enumerate(clipes, start=1):
        if progresso:
            progresso(k, len(clipes), c["nome"])
        try:
            mtime = os.path.getmtime(c["caminho"])
        except OSError:
            mtime = None
        chave = (c["caminho"], mtime, round(c["ini_s"], 2), round(c["dur_s"], 2))
        m = _CACHE_MEDIDAS.get(chave)
        if m is None:
            m = medir_clipe(c["caminho"], c["ini_s"], c["dur_s"]) if c["caminho"] else None
            if m is None:  # falha não é guardada: pode ter sido passageira
                if avisos is not None:
                    avisos.append(f"Não consegui ler {c['nome']}; pulei esse clipe.")
            else:
                if len(_CACHE_MEDIDAS) >= _CACHE_MAX:
                    _CACHE_MEDIDAS.pop(next(iter(_CACHE_MEDIDAS)))
                _CACHE_MEDIDAS[chave] = m
        js[k - 1] = janelas(m) if m is not None else []
    return escolher_cenas(js, clipes, duration, shot)


# ── montagem ─────────────────────────────────────────────────────────

def _itens_da_copia(copia, tipo):
    saida = []
    try:
        n = int(copia.GetTrackCount(tipo) or 0)
    except Exception:
        n = 0
    for t in range(1, n + 1):
        saida += [i for i in (copia.GetItemListInTrack(tipo, t) or []) if i.GetType() != "transition"]
    return saida


def limpar_copia(copia):
    itens = _itens_da_copia(copia, "video") + _itens_da_copia(copia, "audio")
    if itens and not copia.DeleteClips(itens, False):
        raise RuntimeError("O DaVinci não conseguiu limpar a cópia da timeline")


def infos_de_cenas(cenas, fps_timeline) -> list:
    """Quadros do CLIPE; nunca passa do trecho usado (duração da timeline convertida ao fps do clipe)."""
    infos = []
    for c in cenas:
        item = c["item"]
        mpi = item.GetMediaPoolItem()
        fps = float(mpi.GetClipProperty("FPS") or 30)
        left = int(item.GetLeftOffset())
        ultimo = left + int(round(item.GetDuration() / fps_timeline * fps)) - 1
        ini = min(left + int(round(c["inicio_s"] * fps)), ultimo)
        fim = min(ini + int(round(c["dur_s"] * fps)) - 1, ultimo)
        infos.append({"mediaPoolItem": mpi, "startFrame": ini, "endFrame": fim, "mediaType": 1})
    return infos


def montar(copia, pool, cenas, fps_timeline) -> list:
    """Esvazia a cópia e põe as cenas na ordem. Devolve os itens criados."""
    limpar_copia(copia)
    criados = pool.AppendToTimeline(infos_de_cenas(cenas, fps_timeline))
    if not criados:
        raise RuntimeError("O DaVinci não aceitou os clipes na cópia da timeline")
    return list(criados)
