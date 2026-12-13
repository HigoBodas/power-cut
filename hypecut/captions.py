"""
Geração de legendas (.srt) a partir de áudio/vídeo, usando a transcrição com
timestamp da Groq via OmniRoute (`transcription.transcribe_verbose`).

Fluxo: arquivo de mídia -> transcrição com segmentos com tempo -> .srt no
padrão SubRip -> pronto pra importar no Resolve (`resolve_connector.import_srt_into_timeline`).
"""

from pathlib import Path

from hypecut import transcription as tr


def _format_timestamp_srt(seconds: float) -> str:
    """Converte segundos em HH:MM:SS,mmm (formato exigido pelo .srt)."""
    if seconds < 0:
        seconds = 0
    total_ms = round(seconds * 1000)
    hours, rem_ms = divmod(total_ms, 3_600_000)
    minutes, rem_ms = divmod(rem_ms, 60_000)
    secs, ms = divmod(rem_ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    """Monta o conteúdo de um arquivo .srt a partir dos `segments` retornados
    por `transcribe_verbose` (cada um com `start`, `end`, `text`)."""
    blocos = []
    for i, seg in enumerate(segments, start=1):
        inicio = _format_timestamp_srt(seg["start"])
        fim = _format_timestamp_srt(seg["end"])
        texto = seg["text"].strip()
        blocos.append(f"{i}\n{inicio} --> {fim}\n{texto}\n")
    return "\n".join(blocos)


def gerar_srt(
    audio_path: str,
    *,
    srt_path: str | None = None,
    api_key: str | None = None,
    base_url: str = tr.DEFAULT_BASE_URL,
    model: str = tr.DEFAULT_MODEL,
    style: str = "padrao",
) -> Path:
    """Transcreve `audio_path` e salva um .srt ao lado dele (ou em `srt_path`
    se informado). Retorna o caminho do .srt gerado.
    
    O parâmetro `style` permite definir o estilo de legenda (ex: "padrao", "blur_flip").
    Na implementação futura, essa flag direcionará o Resolve a usar o template
    correto (Text+ / Macro .setting) na hora da importação.
    """
    resultado = tr.transcribe_verbose(audio_path, api_key=api_key, base_url=base_url, model=model)
    segments = resultado.get("segments") or []
    if not segments:
        raise tr.TranscriptionError(
            "A transcrição não retornou segmentos com timestamp — "
            "confira se o modelo/endpoint suporta response_format=verbose_json."
        )

    destino = Path(srt_path) if srt_path else Path(audio_path).with_suffix(".srt")
    destino.write_text(segments_to_srt(segments), encoding="utf-8")
    return destino
