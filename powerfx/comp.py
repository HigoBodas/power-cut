"""Transforma o .setting de um efeito numa composição (.comp) para TimelineItem.ImportFusionComp.

O .setting é `{ Tools = ordered() { NOME = MacroOperator {...} }, ActiveTool = "NOME" }`.
A comp liga MediaIn1 -> NOME -> MediaOut1.
"""


def efeito_para_comp(texto_setting: str, nome_macro: str) -> str:
    corpo = texto_setting.strip()
    assert corpo.startswith("{") and corpo.endswith("}")
    abre = corpo.index("ordered() {") + len("ordered() {")
    fecha = corpo.rindex("ActiveTool")
    # corta o fechamento de Tools e a vírgula da macro (o template põe de novo)
    ferramentas = corpo[abre:fecha].rstrip().rstrip(",").rstrip()[:-1].rstrip().rstrip(",")
    return (
        "Composition {\n"
        "\tTools = ordered() {\n"
        "\t\tMediaIn1 = MediaIn {\n"
        "\t\t\tInputs = { },\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { -110, 0 } },\n"
        "\t\t},\n"
        f"{_ligar_entrada(ferramentas, nome_macro)},\n"
        "\t\tMediaOut1 = MediaOut {\n"
        "\t\t\tInputs = {\n"
        f'\t\t\t\tInput = Input {{ SourceOp = "{nome_macro}", Source = "Output", }},\n'
        "\t\t\t},\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { 220, 0 } },\n"
        "\t\t},\n"
        "\t},\n"
        "}\n"
    )


def _ligar_entrada(ferramentas: str, nome_macro: str) -> str:
    """Põe `MainInput1 = Input { SourceOp = "MediaIn1", Source = "Output" }` nos Inputs da macro."""
    marca = "Inputs = ordered() {"
    i = ferramentas.index(marca) + len(marca)
    ligacao = '\n\t\t\t\tMainInput1 = Input { SourceOp = "MediaIn1", Source = "Output", },'
    return ferramentas[:i] + ligacao + ferramentas[i:]
