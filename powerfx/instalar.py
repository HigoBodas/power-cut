"""Gera a biblioteca POWER FX e instala no DaVinci.  python3 -m powerfx.instalar [--so-gerar]"""
import importlib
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


TEXTURAS = os.path.expanduser("~/Library/Application Support/PowerCut/POWER FX/Texturas")
LUTS = os.path.expanduser("~/Library/Application Support/PowerCut/POWER FX/LUT")
LUTS_RESOLVE = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/PowerCut"

OPCIONAIS = ("transicoes", "efeitos", "pop_rabisco", "cinema", "breakdown")


def _carregar_modulos():
    # importar registra os itens nos dicionários do registro
    for nome in OPCIONAIS:
        try:
            importlib.import_module("powerfx." + nome)
        except ModuleNotFoundError as e:
            if e.name != "powerfx." + nome:  # erro de outro módulo: não engolir
                raise


def _nome_macro(texto):
    return re.search(r'ActiveTool = "([^"]+)"', texto).group(1)


def gerar(saida: str = SAIDA):
    _carregar_modulos()  # módulos de itens ainda inexistentes são ignorados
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


def _copiar_luts(destino, aviso=False):
    origem = os.path.join(AQUI, "lut")
    if not os.path.isdir(origem):
        return
    try:
        os.makedirs(destino, exist_ok=True)
        for nome in os.listdir(origem):
            if nome.lower().endswith(".cube"):
                shutil.copy2(os.path.join(origem, nome), os.path.join(destino, nome))
    except OSError as e:
        if not aviso:
            raise
        print(f"LUT: pasta do DaVinci sem permissão, ignorada ({destino}: {e.__class__.__name__})")


def _copiar_assets(destino):
    """Texturas (poeira etc.) para uso manual como mídia numa trilha com modo Screen.
    Nunca dentro de Effects/POWER FX: Loader com arquivo derrubou o Resolve."""
    origem = os.path.join(AQUI, "assets")
    if not os.path.isdir(origem):
        return
    os.makedirs(destino, exist_ok=True)
    for nome in os.listdir(origem):
        if nome.lower().endswith(".png"):
            shutil.copy2(os.path.join(origem, nome), os.path.join(destino, nome))


def instalar_luts(luts: str = LUTS, luts_resolve: str = LUTS_RESOLVE):
    """Só as LUTs (.cube), sem regravar transições/efeitos."""
    _copiar_luts(luts)
    _copiar_luts(luts_resolve, aviso=True)


def instalar(saida: str = SAIDA, destino: str = RESOLVE_EDIT, comps: str = COMPS,
             luts: str = LUTS, luts_resolve: str = LUTS_RESOLVE, texturas: str = None):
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
    if texturas is None and destino == RESOLVE_EDIT:  # instalação real; em testes só com destino explícito
        texturas = TEXTURAS
    if texturas:
        _copiar_assets(texturas)
    _copiar_luts(luts)
    _copiar_luts(luts_resolve, aviso=True)


def main():
    feitos = gerar()
    if "--so-gerar" not in sys.argv:
        instalar()
    for pasta, nome, _ in feitos:
        print(f"{pasta:12} {nome}")
    print(len(feitos), "arquivos")


if __name__ == "__main__":
    main()
