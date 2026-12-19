import os
import re

from powerfx import registro, breakdown  # noqa: F401

TRANS = ["PFX Stretch Wipe", "PFX Mosaico"]
EFE = ["PFX Bolinhas", "PFX Pixel Stretch", "PFX Ponto de Luz", "PFX Minimax", "PFX One Frame", "PFX Poeira", "PFX Partículas"]

PERMITIDAS = {"Custom", "Dissolve", "Merge", "Transform", "DirectionalBlur", "HotSpot", "ErodeDilate", "Loader",
              "LumaKeyer", "pEmitter", "pRender", "SoftGlow", "MacroOperator", "GroupOperator"}


def test_breakdown_registrado():
    assert set(TRANS) <= set(registro.TRANSICOES)
    assert set(EFE) <= set(registro.EFEITOS)


def test_textos_bem_formados():
    for nome in TRANS:
        assert "MainInput2" in registro.TRANSICOES[nome]()
    for nome in EFE:
        texto = registro.EFEITOS[nome]()
        assert texto.count("{") == texto.count("}"), nome


def test_poeira_usa_caminho_do_template():
    assert "Setting:poeira-1.png" in registro.EFEITOS["PFX Poeira"]()


def test_breakdown_so_ferramentas_fusion_reais():
    textos = [registro.TRANSICOES[n]() for n in TRANS] + [registro.EFEITOS[n]() for n in EFE]
    for texto in textos:
        ids = set(re.findall(r"^\s*\w+ = ([A-Za-z]\w+) \{", texto, re.M))
        ids -= {"Input", "InstanceInput", "InstanceOutput", "OperatorInfo", "GroupInfo"}
        assert ids <= PERMITIDAS, ids - PERMITIDAS


def test_ids_de_controle_conferidos_na_referencia():
    assert "HotSpotSize" in registro.EFEITOS["PFX Ponto de Luz"]() and "PrimarySize" not in registro.EFEITOS["PFX Ponto de Luz"]()
    part = registro.EFEITOS["PFX Partículas"]()
    assert '"RectRgn"' in part and "RegionType" not in part and '"TwoD"' in part and "MotionBlur" not in part
    assert "floor" not in registro.TRANSICOES["PFX Mosaico"]()  # o parser do Custom não tem floor


def test_texturas_de_poeira_existem():
    from powerfx import instalar
    for n in ("poeira-1.png", "poeira-2.png"):
        assert os.path.getsize(os.path.join(instalar.AQUI, "assets", n)) > 10_000


def test_instalar_copia_texturas(tmp_path):
    from powerfx import instalar
    saida = tmp_path / "saida"
    instalar.gerar(str(saida))
    edit = tmp_path / "Edit"
    instalar.instalar(str(saida), str(edit), str(tmp_path / "Comps"),
                      luts=str(tmp_path / "LUT"), luts_resolve=str(tmp_path / "RLUT"))
    pasta = edit / "Effects" / "POWER FX"
    assert (pasta / "poeira-1.png").is_file() and (pasta / "poeira-2.png").is_file()
    assert (pasta / "PFX Poeira.setting").is_file()
