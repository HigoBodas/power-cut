import re

from powerfx import registro, efeitos, comp

CAMERA = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Push-In Lento", "PFX Blur de Velocidade"]
TODOS = CAMERA + ["PFX Card Polaroid"]


def test_efeitos_registrados():
    assert efeitos.CAMERA == CAMERA
    assert set(TODOS) <= set(registro.EFEITOS)


def test_efeito_tem_uma_entrada_e_controles():
    for nome in TODOS:
        texto = registro.EFEITOS[nome]()
        assert "MainInput1 = InstanceInput" in texto, nome
        assert "MainInput2" not in texto, nome
        assert "MacroOperator" in texto, nome
        assert texto.count("{") == texto.count("}"), nome


def test_controles_inicio_e_duracao_publicados():
    for nome in TODOS:
        texto = registro.EFEITOS[nome]()
        assert 'Name = "Início (frame)"' in texto, nome
        assert 'Name = "Duração (frames)"' in texto, nome


def test_converte_em_comp_ligando_mediain_na_entrada_principal():
    for nome in TODOS:
        texto = registro.EFEITOS[nome]()
        macro = re.search(r'ActiveTool = "([^"]+)"', texto).group(1)
        alvo, entrada = re.search(
            r'MainInput1 = InstanceInput \{\s*SourceOp = "([^"]+)",\s*Source = "([^"]+)"', texto).groups()
        saida = comp.efeito_para_comp(texto, macro)
        assert 'SourceOp = "MediaIn1"' in saida, nome
        m = re.search(rf"^[ \t]*{alvo} = \w+ \{{", saida, re.M)
        assert m, nome
        fim = comp._fim_bloco(saida, m.end() - 1)
        assert f'{entrada} = Input {{ SourceOp = "MediaIn1"' in saida[m.start():fim], nome


def test_so_ferramentas_fusion_conhecidas():
    from powerfx import transicoes  # noqa: F401
    permitidas = {"Transform", "CameraShake", "DirectionalBlur", "BrightnessContrast", "SoftGlow", "Custom",
                  "Background", "Merge", "Shadow", "Dissolve", "Blur", "MacroOperator", "GroupOperator"}
    for nome in TODOS:
        texto = registro.EFEITOS[nome]()
        ids = set(re.findall(r"^\s*\w+ = ([A-Z]\w+) \{", texto, re.M))
        ids -= {"Input", "InstanceInput", "InstanceOutput", "OperatorInfo", "GroupInfo"}
        assert ids <= permitidas, (nome, ids - permitidas)


def test_card_polaroid_encaixa_foto_e_moldura_no_tamanho_do_clipe():
    texto = registro.EFEITOS["PFX Card Polaroid"]()
    assert "self.Input.OriginalWidth" in texto
    assert "Fundo.Width" in texto
    branco = texto[texto.index("Branco = Background"):texto.index("Moldura = Transform")]
    assert re.search(r"UseFrameFormatSettings = Input \{\s*Value = 0,", branco)
    assert "Foto.Input.OriginalWidth" in branco and "Foto.Input.OriginalHeight" in branco
