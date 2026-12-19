"""Transforma o .setting de um efeito numa composição (.comp) para TimelineItem.ImportFusionComp.

O .setting é `{ Tools = ordered() { NOME = MacroOperator {...} }, ActiveTool = "NOME" }`.
A comp liga MediaIn1 -> NOME -> MediaOut1 (as duas pontas ficam nas ferramentas internas).

A entrada principal da macro (MainInput1, um InstanceInput que aponta para uma
ferramenta interna) não é mexida. A ligação ao MediaIn1 entra na tabela
`Inputs` da própria ferramenta interna, no lugar da entrada que ela já tem.
"""
import re


def efeito_para_comp(texto_setting: str, nome_macro: str) -> str:
    corpo = texto_setting.strip()
    if not (corpo.startswith("{") and corpo.endswith("}")):
        raise ValueError("setting inválido: não começa com { e termina com }")
    macro = _trecho_macro(corpo, nome_macro)
    macro = _ligar_entrada_principal(macro, nome_macro)
    saida_op, saida_src = _saida_principal(macro)
    return (
        "Composition {\n"
        "\tTools = ordered() {\n"
        "\t\tMediaIn1 = MediaIn {\n"
        "\t\t\tInputs = { },\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { -110, 0 } },\n"
        "\t\t},\n"
        f"{macro},\n"
        "\t\tMediaOut1 = MediaOut {\n"
        "\t\t\tInputs = {\n"
        f'\t\t\t\tInput = Input {{ SourceOp = "{saida_op}", Source = "{saida_src}", }},\n'
        "\t\t\t},\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { 220, 0 } },\n"
        "\t\t},\n"
        "\t},\n"
        "}\n"
    )


def _saida_principal(macro: str) -> tuple[str, str]:
    """Ferramenta interna e saída que a MainOutput1 da macro aponta.

    No Resolve 21.2.1, ligar o MediaOut1 em "NOME.Output" deixa a entrada solta
    (a macro não tem essa saída); a ligação precisa ir na ferramenta interna.
    """
    m = re.search(r'MainOutput1 = InstanceOutput \{\s*SourceOp = "([^"]+)",\s*Source = "([^"]+)"', macro)
    if not m:
        raise ValueError("macro sem MainOutput1 apontando para uma ferramenta interna")
    return m.group(1), m.group(2)


def _fim_bloco(texto: str, abre: int) -> int:
    """Índice da chave que fecha o bloco aberto em texto[abre] == '{'."""
    nivel = 0
    for i in range(abre, len(texto)):
        if texto[i] == "{":
            nivel += 1
        elif texto[i] == "}":
            nivel -= 1
            if nivel == 0:
                return i
    raise ValueError("chaves desbalanceadas no setting")


def _trecho_macro(corpo: str, nome_macro: str) -> str:
    """Texto da definição `NOME = MacroOperator {...}`, sem a vírgula final."""
    m = re.search(rf"^[ \t]*{re.escape(nome_macro)} = \w+ \{{", corpo, re.M)
    if not m:
        raise ValueError(f"macro {nome_macro!r} não encontrada no setting")
    fim = _fim_bloco(corpo, m.end() - 1)
    return corpo[m.start():fim + 1]


def _ligar_entrada_principal(macro: str, nome_macro: str) -> str:
    """Liga a entrada principal da macro ao MediaIn1, dentro da ferramenta interna alvo."""
    ini = macro.find("Inputs = ordered() {")
    if ini < 0:
        raise ValueError("macro sem tabela Inputs")
    fim_ini = _fim_bloco(macro, ini + len("Inputs = ordered() ") )
    entradas = macro[ini:fim_ini]
    m = re.search(
        r'MainInput1 = InstanceInput \{\s*SourceOp = "([^"]+)",\s*Source = "([^"]+)"', entradas)
    if not m:
        raise ValueError("macro sem MainInput1 apontando para uma ferramenta interna")
    alvo, entrada = m.group(1), m.group(2)
    return _injetar_conexao(macro, alvo, entrada)


def _injetar_conexao(macro: str, alvo: str, entrada: str) -> str:
    """Põe `entrada = Input { SourceOp = "MediaIn1", ... }` na tabela Inputs da ferramenta `alvo`."""
    tools = macro.find("Tools = ordered() {")
    if tools < 0:
        raise ValueError("macro sem ferramentas internas")
    m = re.compile(rf"^[ \t]*{re.escape(alvo)} = \w+ \{{", re.M).search(macro, tools)
    if not m:
        raise ValueError(f"ferramenta interna {alvo!r} não encontrada")
    fim_ferr = _fim_bloco(macro, m.end() - 1)
    ferr_ini = m.start()
    ferramenta = macro[ferr_ini:fim_ferr + 1]
    mi = re.search(r"Inputs = \{", ferramenta)
    if not mi:
        raise ValueError(f"ferramenta {alvo!r} sem tabela Inputs")
    abre_inputs = mi.end() - 1
    tabela_fim = _fim_bloco(ferramenta, abre_inputs)
    tabela = ferramenta[abre_inputs:tabela_fim + 1]
    # remove a entrada existente desse input, se houver
    existente = re.search(rf"^[ \t]*{re.escape(entrada)} = Input \{{", tabela, re.M)
    if existente:
        fim_e = _fim_bloco(tabela, existente.end() - 1)
        inicio_e = existente.start()
        if tabela[fim_e + 1:fim_e + 2] == ",":
            fim_e += 1
        tabela = tabela[:inicio_e] + tabela[fim_e + 1:].lstrip("\n")
    ligacao = (f'\n\t\t\t{entrada} = Input {{ SourceOp = "MediaIn1", Source = "Output", }},')
    tabela = tabela[:1] + ligacao + tabela[1:]
    ferramenta = ferramenta[:abre_inputs] + tabela + ferramenta[tabela_fim + 1:]
    return macro[:ferr_ini] + ferramenta + macro[fim_ferr + 1:]
