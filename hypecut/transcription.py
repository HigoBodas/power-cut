"""
Transcrição de áudio via OmniRoute (Groq Whisper), pra gerar texto/legendas
a partir da trilha de áudio de um clipe antes do corte automático.

Usa o Whisper da Groq (gratuito, rápido) por um servidor OmniRoute.

Configuração (nunca escreva a chave no código):
- OMNIROUTE_FALLBACK_KEY: chave de API do OmniRoute (obrigatória).
- OMNIROUTE_BASE_URL: endereço do OmniRoute (padrão http://localhost:20128).

As variáveis podem vir do ambiente ou de um arquivo `.env` na raiz do
projeto (veja `.env.example`; o `.env` fica fora do git).
"""

import json
import mimetypes
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read_dotenv(name: str) -> str | None:
    """Lê `name` do arquivo `.env` da raiz do projeto, se existir."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.is_file():
        return None
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(f"{name}="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


def _setting(name: str) -> str | None:
    return os.environ.get(name) or _read_dotenv(name)


DEFAULT_BASE_URL = _setting("OMNIROUTE_BASE_URL") or "http://localhost:20128"
DEFAULT_MODEL = "groq/whisper-large-v3-turbo"


class TranscriptionError(RuntimeError):
    """Erro ao transcrever áudio via OmniRoute."""


def _api_key_from_env() -> str | None:
    """Lê OMNIROUTE_FALLBACK_KEY do ambiente ou do `.env` do projeto."""
    return _setting("OMNIROUTE_FALLBACK_KEY")


def _build_multipart(fields: dict[str, str], file_field: str, filename: str, file_bytes: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = bytearray()

    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(f"{value}\r\n".encode())

    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'.encode())
    body.extend(f"Content-Type: {content_type}\r\n\r\n".encode())
    body.extend(file_bytes)
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    return bytes(body), boundary


def transcribe_verbose(
    audio_path: str,
    *,
    api_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    timeout: float = 180.0,
) -> dict:
    """Transcreve um arquivo de áudio/vídeo local via OmniRoute e retorna a
    resposta completa (texto + `segments` com `start`/`end` em segundos).

    É a base pra gerar legendas com timestamp real — `transcribe_audio()`
    abaixo é só um atalho pra quem precisa só do texto corrido.

    A chave vem de `api_key` ou de OMNIROUTE_FALLBACK_KEY (ambiente ou `.env`
    do projeto), nessa ordem.
    """
    key = api_key or _api_key_from_env()
    if not key:
        raise TranscriptionError(
            "Nenhuma API key do OmniRoute encontrada. Defina OMNIROUTE_FALLBACK_KEY, "
            "passe api_key=, ou crie o arquivo .env a partir do .env.example."
        )

    with open(audio_path, "rb") as f:
        file_bytes = f.read()

    body, boundary = _build_multipart(
        {
            "model": model,
            "response_format": "verbose_json",
            "timestamp_granularities[]": "segment",
        },
        "file",
        os.path.basename(audio_path),
        file_bytes,
    )

    req = urllib.request.Request(
        f"{base_url}/api/v1/audio/transcriptions",
        data=body,
        headers={
            "x-api-key": key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise TranscriptionError(f"Falha na transcrição ({e.code}): {detail}") from e
    except urllib.error.URLError as e:
        raise TranscriptionError(
            f"Não consegui conectar ao OmniRoute em {base_url} ({e}). "
            "Ele está rodando? (`omniroute status` ou abra o app)."
        ) from e

    if "text" not in data:
        raise TranscriptionError(f"Resposta inesperada da API: {data}")
    return data


def transcribe_audio(
    audio_path: str,
    *,
    api_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    timeout: float = 120.0,
) -> str:
    """Transcreve um arquivo de áudio/vídeo local via OmniRoute e retorna só o
    texto corrido (sem timestamp). Pra legendas, use `transcribe_verbose`.
    """
    key = api_key or _api_key_from_env()
    if not key:
        raise TranscriptionError(
            "Nenhuma API key do OmniRoute encontrada. Defina OMNIROUTE_FALLBACK_KEY, "
            "passe api_key=, ou crie o arquivo .env a partir do .env.example."
        )

    with open(audio_path, "rb") as f:
        file_bytes = f.read()

    body, boundary = _build_multipart(
        {"model": model}, "file", os.path.basename(audio_path), file_bytes
    )

    req = urllib.request.Request(
        f"{base_url}/api/v1/audio/transcriptions",
        data=body,
        headers={
            "x-api-key": key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise TranscriptionError(f"Falha na transcrição ({e.code}): {detail}") from e
    except urllib.error.URLError as e:
        raise TranscriptionError(
            f"Não consegui conectar ao OmniRoute em {base_url} ({e}). "
            "Ele está rodando? (`omniroute status` ou abra o app)."
        ) from e

    text = data.get("text")
    if text is None:
        raise TranscriptionError(f"Resposta inesperada da API: {data}")
    return text
