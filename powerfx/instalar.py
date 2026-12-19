"""Gera a biblioteca POWER FX e instala no DaVinci.  python3 -m powerfx.instalar [--so-gerar]"""
import os
import re
import shutil
import sys

from powerfx import registro
from powerfx.comp import efeito_para_comp

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "saida")
RESOLVE_EDIT = os.path.expanduser(
    "~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit")
COMPS = os.path.expanduser("~/Library/Application Support/PowerCut/POWER FX/Comps")


def _carregar_modulos():
    # importar registra os itens nos dicionários do registro
    from powerfx import transicoes, efeitos, pop_rabisco  # noqa: F401


def _nome_macro(texto):
    return re.search(r'ActiveTool = "([^"]+)"', texto).group(1)


def gerar(saida: str = SAIDA):
    try:
        _carregar_modulos()
    except ImportError:
        pass  # Task 1: os módulos de itens ainda não existem
    feitos = []
    grupos = (("Transitions", registro.TRANSICOES), ("Effects", registro.EFEITOS), ("Titles", registro.TITULOS))
    for pasta, grupo in grupos:
        for nome, fn in grupo.items():
            texto = fn()
            caminho = os.path.join(saida, pasta, nome + ".setting")
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            feitos.append((pasta, nome, caminho))
            if pasta == "Effects":
                comp = os.path.join(saida, "Comps", nome + ".comp")
                os.makedirs(os.path.dirname(comp), exist_ok=True)
                with open(comp, "w", encoding="utf-8") as f:
                    f.write(efeito_para_comp(texto, _nome_macro(texto)))
                feitos.append(("Comps", nome, comp))
    if not feitos:  # Task 1 sem itens ainda: um item de teste para provar o caminho
        from powerfx.hmlua import O, I, tool, macro
        t = O()
        t["Xf"] = tool("Transform", {"Size": I(1.0)}, (0, 0))
        texto = macro("PFX_Vazio", t, [], "Xf", main_input=("Xf", "Input"))
        caminho = os.path.join(saida, "Effects", "PFX Vazio.setting")
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        open(caminho, "w", encoding="utf-8").write(texto)
        feitos.append(("Effects", "PFX Vazio", caminho))
    return feitos


def instalar(saida: str = SAIDA, destino: str = RESOLVE_EDIT, comps: str = COMPS):
    for pasta in ("Transitions", "Effects", "Titles"):
        origem = os.path.join(saida, pasta)
        if not os.path.isdir(origem):
            continue
        alvo = os.path.join(destino, pasta, "POWER FX")
        if os.path.isdir(alvo):
            shutil.rmtree(alvo)
        shutil.copytree(origem, alvo)
    origem = os.path.join(saida, "Comps")
    if os.path.isdir(origem) and destino == RESOLVE_EDIT:
        if os.path.isdir(comps):
            shutil.rmtree(comps)
        shutil.copytree(origem, comps)


def main():
    feitos = gerar()
    if "--so-gerar" not in sys.argv:
        instalar()
    for pasta, nome, _ in feitos:
        print(f"{pasta:12} {nome}")
    print(len(feitos), "arquivos")


if __name__ == "__main__":
    main()
