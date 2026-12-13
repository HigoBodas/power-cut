import cv2
import numpy as np

_HAAR_CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

# Frames são reduzidos pra essa largura antes de qualquer análise (nitidez,
# movimento, detecção de rosto). O ganho de custo no Haar Cascade e no
# mediapipe é real e grande mesmo com uma redução moderada — fomos
# conservadores (960px, não 640px) de propósito: a nitidez (Laplacian
# variance) É sensível à resolução — downscale agressivo demais faz clipe
# nítido e borrado convergirem pro mesmo valor baixo, o que mudaria o
# resultado do score, não só a velocidade. 960px preserva detalhe suficiente
# pra manter a nitidez discriminativa e ainda corta boa parte do custo do
# Haar Cascade (que escala ~quadraticamente com a dimensão linear).
_ANALYSIS_MAX_WIDTH = 960

# Mantém só a última captura de vídeo aberta — como os motores pontuam vários
# segmentos do mesmo clipe em sequência (um por cena detectada), isso evita
# reabrir o arquivo (parse do container) a cada segmento. Fica só 1 em cache
# de propósito: o padrão de acesso é sempre "vários segmentos do MESMO clipe
# em sequência", nunca alternando entre clipes.
_capture_cache: dict[str, cv2.VideoCapture] = {}


def _get_capture(file_path: str) -> cv2.VideoCapture:
    cached_path = next(iter(_capture_cache), None)
    if cached_path == file_path:
        return _capture_cache[file_path]
    for cap in _capture_cache.values():
        cap.release()
    _capture_cache.clear()
    cap = cv2.VideoCapture(file_path)
    _capture_cache[file_path] = cap
    return cap


def release_cached_captures() -> None:
    """Libera qualquer VideoCapture em cache. Chamar ao final de uma análise
    completa (todos os clipes), não entre segmentos do mesmo clipe."""
    for cap in _capture_cache.values():
        cap.release()
    _capture_cache.clear()


def _downscale(frame: np.ndarray, max_width: int = _ANALYSIS_MAX_WIDTH) -> np.ndarray:
    height, width = frame.shape[:2]
    if width <= max_width:
        return frame
    scale = max_width / width
    return cv2.resize(frame, (max_width, int(height * scale)), interpolation=cv2.INTER_AREA)


def read_sample_frames(file_path: str, start_sec: float, end_sec: float, count: int = 5) -> list[np.ndarray]:
    """Lê até `count` frames amostrados entre start_sec e end_sec, já
    reduzidos pra _ANALYSIS_MAX_WIDTH. Reaproveita a captura aberta se o
    último arquivo lido foi o mesmo (ver _get_capture)."""
    cap = _get_capture(file_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    start_frame = int(start_sec * fps)
    end_frame = max(start_frame + 1, int(end_sec * fps))

    frames = []
    for idx in sample_frame_indices(start_frame, end_frame, count):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if ok:
            frames.append(_downscale(frame))
    return frames


def read_frame_at(file_path: str, sec: float) -> np.ndarray | None:
    """Lê um único frame no instante `sec`, já reduzido. Usado pra pegar o
    frame "do meio" de um segmento (ex.: EngineC)."""
    cap = _get_capture(file_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(sec * fps))
    ok, frame = cap.read()
    return _downscale(frame) if ok else None


def sharpness_score(frame: np.ndarray) -> float:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def motion_score(frame_a: np.ndarray, frame_b: np.ndarray) -> float:
    gray_a = cv2.cvtColor(frame_a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(frame_b, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(gray_a, gray_b)
    return float(np.mean(diff))


def load_haar_cascade() -> cv2.CascadeClassifier:
    return cv2.CascadeClassifier(_HAAR_CASCADE_PATH)


def face_presence_score_haar(frame: np.ndarray, cascade: cv2.CascadeClassifier) -> float:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
    if len(faces) == 0:
        return 0.0
    frame_area = frame.shape[0] * frame.shape[1]
    largest_face_area = max(w * h for (_, _, w, h) in faces)
    return float(min(1.0, largest_face_area / frame_area * 8))


def sample_frame_indices(start_frame: int, end_frame: int, count: int) -> list[int]:
    span = max(1, end_frame - start_frame)
    step = max(1, span // count)
    indices = [start_frame + i * step for i in range(count)]
    return [i for i in indices if i < end_frame]
