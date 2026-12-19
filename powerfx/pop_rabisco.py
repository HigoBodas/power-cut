"""Pop Rabisco: lettering com pop e rabiscos que se desenham (técnica de motion institucional, arte própria).

Expressões do Fusion: trigonometria em radianos.
"""
from powerfx.hmlua import O, I, IE, IS, L, T, tool, uc_number, macro, pub, prog, e_out_back, e_out_cubic, e_in_cubic
from powerfx.registro import titulo, COR

NOMES = ["PFX Palavra Pop", "PFX Palavra Partida", "PFX Número Destaque", "PFX Faixa Revelação",
         "PFX Rabisco Brilho", "PFX Rabisco Asterisco", "PFX Rabisco Estrela",
         "PFX Rabisco Linha Ondulada", "PFX Rabisco Zigue-zague", "PFX Rabisco Explosão"]

FONTE = "Poppins"
PIN = prog(0, "Saida.InDur")
POUT = prog("comp.RenderEnd-Saida.OutDur", "Saida.OutDur")
GIRO = "8*sin(time*0.10472)"  # ±8° suave, 6° por quadro (0.10472 rad)

# Quadro vertical: os tamanhos seguem a LARGURA do quadro, então em 9:16 tudo ficaria ~1/3 do tamanho.
# "Ref" (Background no formato do quadro) deixa ler a proporção; V = 1,7 em vertical e 1 em horizontal.
V = "iif(Ref.Height>Ref.Width,1.7,1)"
# Posições Y dos textos são normalizadas pela ALTURA; este fator mantém o empilhamento igual ao 16:9.
YK = "(0.5625*Ref.Width/Ref.Height)"


def _ref(t):
    t["Ref"] = tool("Background", {"UseFrameFormatSettings": I(1)}, (0, -80))


def _cy(y):
    """Centro Y (normalizado pela altura) de uma peça empilhada, compensado pela proporção do quadro."""
    return f"0.5+({round(y - 0.5, 4)})*{YK}"


def _centro(x, y):
    return IE(f"Point({x}, {_cy(y)})")


def _saida(t, src, extra_user=None, extra_inputs=None, in_dur=12, out_dur=8, pos=(600, 0)):
    """Transform final: escala pop na entrada, encolhe e some na saída; guarda os controles."""
    u = O()
    u["InDur"] = uc_number("Entrada (frames)", in_dur, 0, 60, integer=True)
    u["OutDur"] = uc_number("Saída (frames)", out_dur, 0, 60, integer=True)
    u["Escala"] = uc_number("Tamanho geral", 1, 0.1, 3)
    if extra_user:
        u.update(extra_user)
    _ref(t)
    d = {"Input": IS(src), "InDur": I(in_dur), "OutDur": I(out_dur), "Escala": I(1),
         "Pivot": IE("Point(Saida.Center.X, Saida.Center.Y)"),
         "Size": IE(f"Saida.Escala*{V}*{e_out_back(PIN, 1.7)}*(1-{e_in_cubic(POUT)})")}
    if extra_inputs:
        d.update(extra_inputs)
    t["Saida"] = tool("Transform", d, pos, user=u)


def _texto(texto, estilo, tam, rgb, centro=(0.5, 0.5), pos=(0, 0)):
    return tool("TextPlus", {
        "UseFrameFormatSettings": I(1), "StyledText": I(texto), "Font": I(FONTE), "Style": I(estilo),
        "Size": I(tam), "Red1": I(rgb[0]), "Green1": I(rgb[1]), "Blue1": I(rgb[2]),
        "Center": I(centro) if centro == (0.5, 0.5) else _centro(*centro),
    }, pos)


def _pubs_texto(op, padrao):
    return [pub(op, "StyledText", "Texto", padrao), pub(op, "Font", "Fonte"), pub(op, "Style", "Estilo"),
            pub(op, "Size", "Tamanho"), pub(op, "Red1", "Cor", group=1), pub(op, "Green1", "Cor", group=1),
            pub(op, "Blue1", "Cor", group=1)]


def _pubs_saida():
    return [pub("Saida", "Center", "Posição", (0.5, 0.5)), pub("Saida", "InDur", "Entrada (frames)", 12),
            pub("Saida", "OutDur", "Saída (frames)", 8), pub("Saida", "Escala", "Tamanho geral", 1)]


def _pubs_cor(op, rgb, nome="Cor", group=1):
    return [pub(op, "Red", nome, rgb[0], group=group), pub(op, "Green", nome, rgb[1], group=group),
            pub(op, "Blue", nome, rgb[2], group=group)]


@titulo("PFX Palavra Pop")
def palavra_pop():
    t = O()
    t["Texto"] = _texto("Sonhos", "ExtraBold", 0.16, COR["branco"])
    _saida(t, "Texto", pos=(110, 0))
    return macro("PFX_PalavraPop", t, _pubs_texto("Texto", "Sonhos") + _pubs_saida(), "Saida")


@titulo("PFX Palavra Partida")
def palavra_partida():
    """Duas linhas (sílabas) que entram uma depois da outra, a 2ª com atraso."""
    t = O()
    t["L1"] = _texto("Edu", "ExtraBold", 0.17, COR["branco"], (0.42, 0.56))
    t["L2"] = _texto("cação", "ExtraBold", 0.17, COR["branco"], (0.55, 0.42), pos=(0, 40))
    atraso = prog("Saida.InDur*0.45", "Saida.InDur")
    t["L2Pop"] = tool("Transform", {"Size": IE(e_out_back(atraso, 1.7)), "Pivot": _centro(0.55, 0.42),
                                    "Input": IS("L2")}, (110, 40))
    t["Junta"] = tool("Merge", {"Background": IS("L1"), "Foreground": IS("L2Pop"), "PerformDepthMerge": I(0)},
                      (220, 0))
    _saida(t, "Junta", in_dur=16, pos=(330, 0))
    pubs = [pub("L1", "StyledText", "Linha 1", "Edu"), pub("L2", "StyledText", "Linha 2", "cação"),
            pub("L1", "Font", "Fonte"), pub("L1", "Size", "Tamanho 1"), pub("L2", "Size", "Tamanho 2")] + _pubs_saida()
    return macro("PFX_PalavraPartida", t, pubs, "Saida")


def _rabisco_linha(pontos, largura=0.006, cor=COR["laranja"], pos=(0, 0), reta=False):
    """Linha aberta que se desenha: WriteLength 0 -> 1 na entrada.

    Suave: sBSpline. Com reta=True: sPolygon de pontos lineares (quinas vivas, ex.: zigue-zague).
    """
    d = {"Solid": I(0), "BorderWidth": I(largura), "CapStyle": I(1),
         "WriteLength": IE(e_out_cubic(PIN)),
         "Red": I(cor[0]), "Green": I(cor[1]), "Blue": I(cor[2])}
    if reta:
        pts = ", ".join(f"{{ Linear = true, X = {x}, Y = {y} }}" for x, y in pontos)
        d["JoinStyle"] = I(2)  # quina em ponta
        d["Polyline"] = T("Input", {"Value": L("Polyline { Points = { " + pts + " } }")})
        return tool("sPolygon", d, pos)
    pts = ", ".join(f"{{ X = {x}, Y = {y} }}" for x, y in pontos)
    d["Polyline"] = T("Input", {"Value": L("BSplinePolyline { Closed = false, Points = { " + pts + " } }")})
    return tool("sBSpline", d, pos)


@titulo("PFX Número Destaque")
def numero_destaque():
    t = O()
    t["Num"] = _texto("2027", "Black", 0.3, COR["laranja"], (0.5, 0.55))
    t["Sub"] = _texto("Matrículas", "Bold", 0.06, COR["branco"], (0.5, 0.75), pos=(0, 40))
    t["Risco1"] = _rabisco_linha([(-0.18, 0), (-0.06, 0.012), (0.06, -0.01), (0.18, 0.006)], pos=(0, 80))
    t["Risco2"] = _rabisco_linha([(-0.14, -0.03), (0, -0.018), (0.14, -0.035)], pos=(0, 120))
    t["RiscosM"] = tool("sMerge", {"Input1": IS("Risco1"), "Input2": IS("Risco2")}, (110, 100))
    t["RiscosXf"] = tool("sTransform", {"Input": IS("RiscosM"), "YOffset": I(-0.17)}, (220, 100))
    t["Riscos"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("RiscosXf")}, (330, 100))
    t["J1"] = tool("Merge", {"Background": IS("Riscos"), "Foreground": IS("Num"), "PerformDepthMerge": I(0)},
                   (440, 0))
    t["J2"] = tool("Merge", {"Background": IS("J1"), "Foreground": IS("Sub"), "PerformDepthMerge": I(0)}, (550, 0))
    _saida(t, "J2", pos=(660, 0))
    pubs = [pub("Num", "StyledText", "Número", "2027"), pub("Sub", "StyledText", "Texto de cima", "Matrículas"),
            pub("Num", "Red1", "Cor do número", group=1), pub("Num", "Green1", "Cor do número", group=1),
            pub("Num", "Blue1", "Cor do número", group=1)] + _pubs_saida()
    return macro("PFX_NumeroDestaque", t, pubs, "Saida")


@titulo("PFX Faixa Revelação")
def faixa_revelacao():
    """Faixa de cor varre a tela da esquerda e o texto aparece em cima dela."""
    t = O()
    varre = e_out_cubic(prog(0, "Saida.InDur*0.7"))
    t["Faixa"] = tool("sRectangle", {"Width": IE(f"1.2*{varre}"), "Height": I(0.16),
                                     "Translate.X": IE(f"-0.6+0.6*{varre}"),
                                     "Red": I(COR["azul"][0]), "Green": I(COR["azul"][1]),
                                     "Blue": I(COR["azul"][2])}, (0, 0))
    t["FaixaR"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Faixa")}, (110, 0))
    t["Texto"] = _texto("Uma história", "ExtraBold", 0.1, COR["branco"], pos=(0, 40))
    t["TextoFade"] = tool("BrightnessContrast", {
        "Alpha": I(1), "Gain": IE(e_out_cubic(prog("Saida.InDur*0.4", "Saida.InDur*0.6"))),
        "Input": IS("Texto")}, (110, 40))
    t["Junta"] = tool("Merge", {"Background": IS("FaixaR"), "Foreground": IS("TextoFade"),
                                "PerformDepthMerge": I(0)}, (220, 0))
    _ref(t)
    t["Saida"] = tool("Transform", {"Input": IS("Junta"), "InDur": I(16), "Escala": I(1),
                                    "Pivot": IE("Point(Saida.Center.X, Saida.Center.Y)"),
                                    "Size": IE(f"Saida.Escala*{V}")}, (330, 0),
                      user=O({"InDur": uc_number("Entrada (frames)", 16, 0, 60, integer=True),
                              "Escala": uc_number("Tamanho geral", 1, 0.1, 3)}))
    pubs = (_pubs_texto("Texto", "Uma história") + _pubs_cor("Faixa", COR["azul"], "Cor da faixa", 2)
            + [pub("Saida", "Center", "Posição", (0.5, 0.5)), pub("Saida", "InDur", "Entrada (frames)", 16),
               pub("Saida", "Escala", "Tamanho geral", 1)])
    return macro("PFX_FaixaRevelacao", t, pubs, "Saida")


def _rabisco_forma(nome_macro, forma, cor):
    """Estrela que se desenha (contorno) e depois balança levemente; sRender + saída pop."""
    t = O()
    t["Forma"] = forma
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Forma")}, (110, 0))
    _saida(t, "Render", extra_inputs={"Angle": IE(GIRO)}, pos=(220, 0))
    pubs = _pubs_cor("Forma", cor) + [pub("Forma", "BorderWidth", "Espessura", 0.008)] + _pubs_saida()
    return macro(nome_macro, t, pubs, "Saida")


def _estrela(pontas, profundidade, tam, cor):
    """Estrela só de contorno que se escreve (WriteLength 0 -> 1)."""
    return tool("sStar", {"Points": I(pontas), "Depth": I(profundidade), "Width": I(tam), "Height": I(tam),
                          "Solid": I(0), "BorderWidth": I(0.008), "WriteLength": IE(e_out_cubic(PIN)),
                          "Red": I(cor[0]), "Green": I(cor[1]), "Blue": I(cor[2])}, (0, 0))


@titulo("PFX Rabisco Brilho")
def rabisco_brilho():
    return _rabisco_forma("PFX_RabiscoBrilho", _estrela(4, 0.18, 0.12, COR["branco"]), COR["branco"])


@titulo("PFX Rabisco Asterisco")
def rabisco_asterisco():
    return _rabisco_forma("PFX_RabiscoAsterisco", _estrela(8, 0.08, 0.14, COR["laranja"]), COR["laranja"])


@titulo("PFX Rabisco Estrela")
def rabisco_estrela():
    return _rabisco_forma("PFX_RabiscoEstrela", _estrela(5, 0.45, 0.12, COR["laranja"]), COR["laranja"])


def _rabisco_aberto(nome_macro, pontos, cor, reta=False):
    t = O()
    t["Forma"] = _rabisco_linha(pontos, 0.007, cor, reta=reta)
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Forma")}, (110, 0))
    _saida(t, "Render", pos=(220, 0))
    pubs = _pubs_cor("Forma", cor) + [pub("Forma", "BorderWidth", "Espessura", 0.007)] + _pubs_saida()
    return macro(nome_macro, t, pubs, "Saida")


@titulo("PFX Rabisco Linha Ondulada")
def rabisco_ondulada():
    pts = [(round(-0.2 + i * 0.05, 4), 0.02 * (1 if i % 2 else -1)) for i in range(9)]
    return _rabisco_aberto("PFX_RabiscoOndulada", pts, COR["laranja"])


@titulo("PFX Rabisco Zigue-zague")
def rabisco_zigue():
    pts = [(round(-0.15 + i * 0.05, 4), 0.03 * (1 if i % 2 else -1)) for i in range(7)]
    return _rabisco_aberto("PFX_RabiscoZigue", pts, COR["azul_claro"], reta=True)


@titulo("PFX Rabisco Explosão")
def rabisco_explosao():
    """Traços curtos saindo do centro (sDuplicate de um traço girado)."""
    t = O()
    t["Traco"] = _rabisco_linha([(0.05, 0), (0.1, 0)], 0.008, COR["laranja"])
    t["Copias"] = tool("sDuplicate", {"Copies": I(7), "ZRotation": I(45), "Input": IS("Traco")}, (110, 0))
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Copias")}, (220, 0))
    _saida(t, "Render", pos=(330, 0))
    pubs = _pubs_cor("Traco", COR["laranja"]) + _pubs_saida()
    return macro("PFX_RabiscoExplosao", t, pubs, "Saida")
