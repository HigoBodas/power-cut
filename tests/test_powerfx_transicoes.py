from powerfx import registro, transicoes  # noqa: F401

NOMES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]


def test_seis_transicoes_registradas():
    assert transicoes.NOMES == NOMES
    assert set(NOMES) <= set(registro.TRANSICOES)


def test_cada_transicao_tem_duas_entradas_e_progresso():
    for nome in NOMES:
        texto = registro.TRANSICOES[nome]()
        assert "MainInput1 = InstanceInput" in texto, nome
        assert "MainInput2 = InstanceInput" in texto, nome
        assert "comp.RenderEnd" in texto, nome
        assert "GroupOperator" in texto, nome
        assert texto.count("{") == texto.count("}"), nome


def test_estrutura_do_grupo():
    import re
    for nome in NOMES:
        texto = registro.TRANSICOES[nome]()
        ferramentas = set(re.findall(r"^\t{3,4}(\w+) = (?!InstanceInput|InstanceOutput|Input\b)\w+ \{", texto, re.M))
        for entrada in ("MainInput1", "MainInput2"):
            m = re.search(entrada + r' = InstanceInput \{ SourceOp = "(\w+)"', texto)
            assert m and m.group(1) in ferramentas, (nome, entrada)
        assert texto.count("MainOutput1 =") == 1, nome
        saida = re.search(r'MainOutput1 = InstanceOutput \{\s*SourceOp = "(\w+)"', texto)
        assert saida and saida.group(1) in ferramentas, nome
        if "Ctrl.Forca" in texto:
            assert re.search(r'Ctrl = Transform \{', texto), nome
            bloco = texto[texto.index("Ctrl = Transform"):]
            assert re.search(r"UserControls = ordered\(\) \{\s*Forca = \{", bloco), nome


def test_blur_whip_e_spin_maximo_no_corte():
    # blur de saida cresce com P_SAI, de entrada cai com (1-P_ENTRA): pico no corte, sem sin()
    import re
    for nome in ("PFX Whip Pan", "PFX Spin"):
        texto = registro.TRANSICOES[nome]()
        comprimentos = re.findall(r"Length = Input \{\s*Expression = \"([^\"]+)\"", texto)
        assert len(comprimentos) == 2, nome
        assert all("sin(" not in c for c in comprimentos), nome
        assert "1-" in comprimentos[1], nome
