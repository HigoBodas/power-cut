#!/usr/bin/env python3
"""
Gera legenda (.srt) automática pra um arquivo de áudio/vídeo, usando o Whisper
da Groq através do OmniRoute, e opcionalmente já importa na timeline atual do
DaVinci Resolve (se o Resolve estiver aberto com um projeto).

Uso:
    python3 scripts/gerar_legendas.py caminho/do/video.mp4
    python3 scripts/gerar_legendas.py caminho/do/video.mp4 --sem-resolve
    python3 scripts/gerar_legendas.py caminho/do/video.mp4 --saida legenda.srt
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hypecut import captions, transcription  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("arquivo", help="Caminho do arquivo de áudio ou vídeo")
    parser.add_argument("--saida", default=None, help="Caminho do .srt de saída (default: mesmo nome do arquivo)")
    parser.add_argument("--sem-resolve", action="store_true", help="Só gera o .srt, não tenta importar no Resolve")
    args = parser.parse_args()

    if not Path(args.arquivo).exists():
        print(f"ERRO: arquivo não encontrado: {args.arquivo}", file=sys.stderr)
        sys.exit(1)

    print(f"Transcrevendo {args.arquivo}...", file=sys.stderr)
    try:
        srt_path = captions.gerar_srt(args.arquivo, srt_path=args.saida)
    except transcription.TranscriptionError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Legenda salva em: {srt_path}", file=sys.stderr)

    if args.sem_resolve:
        return

    # A API do Resolve não tem um jeito documentado de importar .srt direto
    # na timeline (pesquisamos e confirmamos isso) — o melhor que dá pra
    # automatizar é colocar o arquivo na Media Pool; o resto (arrastar pra
    # timeline / ativar a trilha de legenda) é manual, e tudo bem.
    try:
        from hypecut import resolve_connector as rc

        resolve_app = rc.get_resolve_app()
        project = rc.get_current_project(resolve_app)
        itens = rc.try_import_srt_to_media_pool(project, str(srt_path))
        if itens:
            print(f"Legenda '{srt_path.name}' adicionada à Media Pool. Arraste pra timeline pra usar.", file=sys.stderr)
        else:
            print("Não deu pra confirmar a importação automática na Media Pool.", file=sys.stderr)
            print(f"Importe manualmente: Media Pool → botão direito → Import Media → {srt_path}", file=sys.stderr)
    except rc.ResolveConnectionError as e:
        print(f"Aviso: Resolve não está acessível agora ({e}).", file=sys.stderr)
        print(f"O .srt já está pronto em {srt_path} — importe manualmente quando abrir o Resolve.", file=sys.stderr)


if __name__ == "__main__":
    main()
