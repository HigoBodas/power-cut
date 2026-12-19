import os
import re

from powerfx import registro, breakdown  # noqa: F401

TRANS = ["PFX Stretch Wipe", "PFX Mosaico"]
EFE = ["PFX Bolinhas", "PFX Pixel Stretch", "PFX Ponto de Luz", "PFX Minimax", "PFX One Frame", "PFX Poeira", "PFX Partículas"]

PERMITIDAS = {"Custom", "Dissolve", "Merge", "Transform", "DirectionalBlur", "HotSpot", "ErodeDilate",
              "LumaKeyer", "pEmitter", "pRender", "SoftGlow", "FastNoise", "BrightnessContrast", "MacroOperator", "GroupOperator"}


def test_breakdown_registrado():
    assert set(TRANS) <= set(registro.TRANSICOES)
    assert set(EFE) <= set(registro.EFEITOS)


def test_textos_bem_formados():
    for nome in TRANS:
        assert "MainInput2" in registro.TRANSICOES[nome]()
    for nome in EFE:
        texto = registro.EFEITOS[nome]()
        assert texto.count("{") == texto.count("}"), nome


def test_poeira_procedural_sem_arquivo():
    texto = registro.EFEITOS["PFX Poeira"]()
    assert "FastNoise" in texto and "Setting:" not in texto and ".png" not in texto


def test_nenhum_macro_usa_loader():
    from powerfx import instalar
    instalar._carregar_modulos()
    for grupo in (registro.TRANSICOES, registro.EFEITOS, registro.TITULOS):
        for nome, fn in grupo.items():
            assert "Loader" not in fn(), nome


def test_stretch_wipe_pontas_limpas_e_forca_na_faixa():
    texto = registro.TRANSICOES["PFX Stretch Wipe"]()
    assert "n1*(1+n2)-n2" in texto and "0.15*Ctrl.Forca" in texto and "s1+n2" in texto


def test_mosaico_sem_pixelar_nas_pontas():
    assert "n1<0.0016" in registro.TRANSICOES["PFX Mosaico"]()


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


def test_instalar_copia_texturas_para_pasta_propria(tmp_path):
    from powerfx import instalar
    saida = tmp_path / "saida"
    instalar.gerar(str(saida))
    edit, tex = tmp_path / "Edit", tmp_path / "Texturas"
    instalar.instalar(str(saida), str(edit), str(tmp_path / "Comps"),
                      luts=str(tmp_path / "LUT"), luts_resolve=str(tmp_path / "RLUT"), texturas=str(tex))
    assert (tex / "poeira-1.png").is_file() and (tex / "poeira-2.png").is_file()
    pasta = edit / "Effects" / "POWER FX"
    assert (pasta / "PFX Poeira.setting").is_file() and not list(pasta.glob("*.png"))


def test_geradores_seguem_resolucao_do_clipe():
    for nome in ("PFX Poeira", "PFX Partículas"):
        texto = registro.EFEITOS[nome]()
        assert "Orig.Input.OriginalWidth" in texto and "Orig.Input.OriginalHeight" in texto, nome
        assert not re.search(r"UseFrameFormatSettings = Input \{\s*Value = 1", texto), nome
