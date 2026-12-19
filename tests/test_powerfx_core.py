import os

from powerfx import registro
from powerfx.comp import efeito_para_comp
from powerfx.hmlua import O, I, IS, tool, macro


def _macro_simples():
    t = O()
    t["Xf"] = tool("Transform", {"Size": I(1.2)}, (0, 0))
    return macro("PFX_Teste", t, [], "Xf", main_input=("Xf", "Input"))


def test_registro_decoradores():
    @registro.efeito("PFX Teste Interno")
    def _f():
        return "x"
    assert registro.EFEITOS["PFX Teste Interno"]() == "x"
    del registro.EFEITOS["PFX Teste Interno"]


def test_progresso_da_transicao_e_clamp():
    p = registro.p_transicao()
    assert "comp.RenderEnd" in p and p.startswith("min(max(")


def test_comp_liga_mediain_e_mediaout():
    texto = efeito_para_comp(_macro_simples(), "PFX_Teste")
    assert "MediaIn1 = MediaIn" in texto
    assert 'MediaOut1 = MediaOut' in texto
    assert 'SourceOp = "MediaIn1"' in texto
    assert 'SourceOp = "PFX_Teste"' in texto
    assert texto.count("{") == texto.count("}")


def test_gerar_e_instalar_em_pasta_temporaria(tmp_path):
    from powerfx import instalar
    feitos = instalar.gerar(str(tmp_path / "saida"))
    assert feitos, "nenhum item gerado"
    for pasta, nome, caminho in feitos:
        assert pasta in ("Transitions", "Effects", "Titles", "Comps")
        assert nome.startswith("PFX ")
        texto = open(caminho, encoding="utf-8").read()
        assert texto.count("{") == texto.count("}"), caminho
    destino = tmp_path / "Edit"
    instalar.instalar(str(tmp_path / "saida"), str(destino))
    for pasta in ("Transitions", "Effects", "Titles"):
        if any(p == pasta for p, _, _ in feitos):
            assert os.listdir(destino / pasta / "POWER FX")
