#!/usr/bin/env python3
"""Analisa um video de referencia (corte real x batida real), sem
depender de nenhum MCP externo — usa os mesmos modulos que o HypeCut ja
usa pra pontuar clipes de verdade.

Uso:
    python3 scripts/analyze_reference_video.py "/caminho/do/video.mp4" \
        --category evento --emotion celebracao

Gera um JSON no formato usado em docs/research/edit-templates/, pronto
pra registrar no banco de templates do projeto.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hypecut.reference_analysis import analyze_reference_video


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="Caminho do video de referencia")
    parser.add_argument("--category", default="", help="Categoria de conteudo (ex: evento, produto)")
    parser.add_argument("--emotion", default="", help="Categoria de emocao (ex: celebracao, adrenalina)")
    parser.add_argument("--out", default=None, help="Caminho do JSON de saida (padrao: docs/research/edit-templates/)")
    args = parser.parse_args()

    template = analyze_reference_video(args.video, args.category, args.emotion)

    out_path = args.out or str(
        Path(__file__).resolve().parent.parent / "docs" / "research" / "edit-templates" /
        f"{Path(template['source_video']).stem}.json"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(template, f, indent=2, ensure_ascii=False)

    print(json.dumps(template, indent=2, ensure_ascii=False))
    print(f"\nSalvo em: {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
