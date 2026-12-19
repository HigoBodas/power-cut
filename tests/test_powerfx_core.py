import importlib
import os
import re

import pytest

from powerfx import registro
from powerfx.comp import efeito_para_comp
from powerfx.hmlua import O, I, IS, tool, macro


def _macro_simples():
    t = O()
    t["Xf"] = tool("Transform", {"Size": I(1.2)}, (0, 0))
    return macro("PFX_Teste", t, [], "Xf", main_input=("Xf", "Input"))


def _macro_com_split():
    t = O()
    t["Split"] = tool("Transform", {"Image1": I(0), "Size": I(1)}, (0, 0))
    return macro("PFX_Split", t, [], "Split", main_input=("Split", "Image1"))


def _bloco_da_ferramenta(texto, nome):
    """Texto da ferramenta `nome = Tipo { ... }` dentro do comp/macro."""
    m = re.search(rf"^[ \t]*{re.escape(nome)} = \w+ \{{", texto, re.M)
    assert m, f"{nome} não encontrada"
    nivel = 0
    for i in range(m.end() - 1, len(texto)):
        if texto[i] == "{":
            nivel += 1
        elif texto[i] == "}":
            nivel -= 1
            if nivel == 0:
                return texto[m.start():i + 1]
    raise AssertionError("bloco não fecha")


def _tabela_inputs(bloco):
    """Texto da tabela `Inputs = {...}` de uma ferramenta (a própria, não a da macro)."""
    m = re.search(r"Inputs = \{", bloco)
    assert m
    nivel = 0
    for i in range(m.end() - 1, len(bloco)):
        if bloco[i] == "{":
            nivel += 1
        elif bloco[i] == "}":
            nivel -= 1
            if nivel == 0:
                return bloco[m.end() - 1:i + 1]
    raise AssertionError("tabela não fecha")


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
    assert "PFX_Teste = MacroOperator" in texto
    assert texto.count("{") == texto.count("}")


def test_macro_tem_um_so_maininput1_e_ligacao_na_ferramenta_alvo():
    texto = efeito_para_comp(_macro_simples(), "PFX_Teste")
    macro_txt = _bloco_da_ferramenta(texto, "PFX_Teste")
    assert macro_txt.count("MainInput1 = ") == 1
    assert 'MainInput1 = InstanceInput' in macro_txt  # entrada da macro intacta
    alvo = _bloco_da_ferramenta(macro_txt, "Xf")
    assert re.search(r'Input = Input \{ SourceOp = "MediaIn1"', _tabela_inputs(alvo))
    assert texto.count("{") == texto.count("}")


def test_ligacao_vai_para_o_input_nomeado_da_ferramenta_alvo():
    texto = efeito_para_comp(_macro_com_split(), "PFX_Split")
    macro_txt = _bloco_da_ferramenta(texto, "PFX_Split")
    assert macro_txt.count("MainInput1 = ") == 1
    alvo = _bloco_da_ferramenta(macro_txt, "Split")
    tabela = _tabela_inputs(alvo)
    assert re.search(r'Image1 = Input \{ SourceOp = "MediaIn1"', tabela)
    assert tabela.count("Image1 = ") == 1  # a entrada antiga foi trocada, não duplicada
    assert "Size = Input" in tabela
    assert texto.count("{") == texto.count("}")


def test_setting_sem_macro_levanta_valueerror():
    with pytest.raises(ValueError):
        efeito_para_comp(_macro_simples(), "NaoExiste")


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
    instalar.instalar(str(tmp_path / "saida"), str(destino), str(tmp_path / "Comps"),
                      luts=str(tmp_path / "LUT"), luts_resolve=str(tmp_path / "LUTR"))
    for pasta in ("Transitions", "Effects", "Titles"):
        if any(p == pasta for p, _, _ in feitos):
            assert os.listdir(destino / pasta / "POWER FX")


def test_erro_de_modulo_alheio_propaga(monkeypatch):
    from powerfx import instalar

    def falha(nome, *a, **k):
        raise ModuleNotFoundError("erro alheio", name="numpy")

    monkeypatch.setattr(importlib, "import_module", falha)
    with pytest.raises(ModuleNotFoundError, match="erro alheio"):
        instalar._carregar_modulos()


def test_modulo_opcional_ausente_e_ignorado(monkeypatch):
    from powerfx import instalar

    def falha(nome, *a, **k):
        raise ModuleNotFoundError("sem módulo", name=nome)

    monkeypatch.setattr(importlib, "import_module", falha)
    instalar._carregar_modulos()  # não levanta


def test_mediaout_liga_na_saida_da_ferramenta_interna():
    # Validado no Resolve 21.2.1 (Task 2): "NOME.Output" não existe numa macro e deixa
    # o MediaOut1 solto (quadro preto); a ligação vai na ferramenta que a MainOutput1 aponta.
    texto = efeito_para_comp(_macro_simples(), "PFX_Teste")
    saida = texto[texto.index("MediaOut1 = MediaOut"):]
    assert 'SourceOp = "Xf", Source = "Output"' in saida
    assert 'SourceOp = "PFX_Teste"' not in saida


def test_pico_usa_radianos():
    # O parser de expressões do Fusion trabalha em radianos (medido na Task 2).
    assert "sin(180*" not in registro.pico("p")
    assert "3.14159265" in registro.pico("p")
