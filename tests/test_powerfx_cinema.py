import os
import re

from powerfx import registro, cinema  # noqa: F401


def test_cinema_registrado():
    assert "PFX Desfoque Rack" in registro.TRANSICOES
    assert {"PFX Foco Revelação", "PFX Câmera na Mão"} <= set(registro.EFEITOS)
    assert "PFX Grão e Vinheta" in registro.TITULOS


def test_desfoque_rack_tem_duas_entradas():
    texto = registro.TRANSICOES["PFX Desfoque Rack"]()
    assert "MainInput2 = InstanceInput" in texto and texto.count("{") == texto.count("}")


def test_cinema_so_ferramentas_fusion_reais():
    permitidas = {"Blur", "Dissolve", "SoftGlow", "CameraShake", "FastNoise", "EllipseMask", "Background",
                  "Merge", "Transform", "BrightnessContrast", "MacroOperator", "GroupOperator"}
    textos = [registro.TRANSICOES["PFX Desfoque Rack"](), registro.EFEITOS["PFX Foco Revelação"](),
              registro.EFEITOS["PFX Câmera na Mão"](), registro.TITULOS["PFX Grão e Vinheta"]()]
    for texto in textos:
        assert texto.count("{") == texto.count("}")
        ids = set(re.findall(r"^\s*\w+ = ([A-Z]\w+) \{", texto, re.M))
        ids -= {"Input", "InstanceInput", "InstanceOutput", "OperatorInfo", "GroupInfo"}
        assert ids <= permitidas, ids - permitidas


def test_lut_no_repositorio():
    from powerfx import instalar
    assert os.path.isfile(os.path.join(instalar.AQUI, "lut", "PFX Cinema Frio.cube"))


def test_instalar_copia_luts(tmp_path):
    from powerfx import instalar
    luts, resolve_luts = tmp_path / "LUT", tmp_path / "ResolveLUT"
    resolve_luts.parent.mkdir(exist_ok=True)
    instalar.instalar(str(tmp_path / "saida"), str(tmp_path / "Edit"), str(tmp_path / "Comps"),
                      luts=str(luts), luts_resolve=str(resolve_luts))
    assert (luts / "PFX Cinema Frio.cube").is_file()
    assert (resolve_luts / "PFX Cinema Frio.cube").is_file()


def test_instalar_luts_resolve_sem_permissao_e_ignorado(tmp_path):
    from powerfx import instalar
    luts = tmp_path / "LUT"
    instalar.instalar(str(tmp_path / "saida"), str(tmp_path / "Edit"), str(tmp_path / "Comps"),
                      luts=str(luts), luts_resolve="/proc/inexistente/PowerCut")
    assert (luts / "PFX Cinema Frio.cube").is_file()
