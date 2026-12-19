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
