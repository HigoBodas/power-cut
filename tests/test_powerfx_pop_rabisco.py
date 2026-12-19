import re

from powerfx import registro, pop_rabisco  # noqa: F401

NOMES = ["PFX Palavra Pop", "PFX Palavra Partida", "PFX Número Destaque", "PFX Faixa Revelação",
         "PFX Rabisco Brilho", "PFX Rabisco Asterisco", "PFX Rabisco Estrela",
         "PFX Rabisco Linha Ondulada", "PFX Rabisco Zigue-zague", "PFX Rabisco Explosão"]


def test_titulos_registrados():
    assert pop_rabisco.NOMES == NOMES
    assert set(NOMES) <= set(registro.TITULOS)


def test_titulos_sem_entrada_de_imagem_e_com_texto_editavel():
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        assert "MainInput" not in texto, nome
        assert texto.count("{") == texto.count("}"), nome
    for nome in NOMES[:4]:
        texto = registro.TITULOS[nome]()
        assert re.search(r'InstanceInput \{[^{}]*Source = "StyledText"', texto), nome


def test_trigonometria_em_radianos():
    # o Fusion usa radianos: nada de argumento em graus (ex.: sin(time*6))
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        assert "sin(time*6)" not in texto, nome
        for expr in re.findall(r'Expression = "([^"]*)"', texto):
            assert not re.search(r"(sin|cos)\(time\*\d+\)", expr), (nome, expr)
    assert "8*sin(time*0.10472)" in registro.TITULOS["PFX Rabisco Estrela"]()


def test_so_ferramentas_fusion_reais():
    permitidas = {"TextPlus", "Merge", "Transform", "BrightnessContrast", "sBSpline", "sMerge", "sTransform",
                  "sRender", "sRectangle", "sStar", "sDuplicate", "sPolygon", "Background", "MacroOperator", "GroupOperator"}
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        ids = set(re.findall(r"^\s*\w+ = ([A-Za-z]\w+) \{", texto, re.M))
        ids -= {"Input", "InstanceInput", "InstanceOutput", "OperatorInfo", "GroupInfo", "BSplinePolyline", "Polyline",
                "ordered"}
        assert ids <= permitidas, (nome, ids - permitidas)


def test_tamanho_geral_e_controle_proprio_nao_a_expressao():
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        m = re.search(r'InstanceInput \{[^{}]*Source = "Escala",[^{}]*Name = "Tamanho geral"', texto)
        assert m, nome
        assert not re.search(r'Source = "Size",[^{}]*Name = "Tamanho geral"', texto), nome
        assert "Saida.Escala*" in texto, nome


def test_quadro_vertical_cresce_e_16x9_fica_igual():
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        assert "iif(Ref.Height>Ref.Width,1.7,1)" in texto, nome
        assert "UseFrameFormatSettings" in texto and "Ref = Background" in texto, nome
    # fator do empilhamento vale 1 em 16:9 (0.5625 * 1920/1080 = 1)
    assert abs(0.5625 * 1920 / 1080 - 1) < 1e-9
    assert "0.5625*Ref.Width/Ref.Height" in registro.TITULOS["PFX Palavra Partida"]()


def test_zigue_zague_tem_quinas_vivas_e_ondulada_continua_suave():
    zz = registro.TITULOS["PFX Rabisco Zigue-zague"]()
    assert "sPolygon" in zz and "Linear = true" in zz and "sBSpline" not in zz
    on = registro.TITULOS["PFX Rabisco Linha Ondulada"]()
    assert "sBSpline" in on and "Linear = true" not in on


def test_faixa_nao_publica_saida_sem_uso():
    texto = registro.TITULOS["PFX Faixa Revelação"]()
    assert "OutDur" not in texto and 'Name = "Saída (frames)"' not in texto
