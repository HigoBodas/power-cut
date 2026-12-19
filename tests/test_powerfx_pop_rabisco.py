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
        assert "StyledText" in registro.TITULOS[nome](), nome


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
                  "sRender", "sRectangle", "sStar", "sDuplicate", "MacroOperator", "GroupOperator"}
    for nome in NOMES:
        texto = registro.TITULOS[nome]()
        ids = set(re.findall(r"^\s*\w+ = ([A-Za-z]\w+) \{", texto, re.M))
        ids -= {"Input", "InstanceInput", "InstanceOutput", "OperatorInfo", "GroupInfo", "BSplinePolyline",
                "ordered"}
        assert ids <= permitidas, (nome, ids - permitidas)
