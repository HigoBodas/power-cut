"""FX Breakdown: técnicas de edição com efeito (equivalentes Fusion de plugins do After).

Expressões do Fusion: trigonometria em radianos (Custom Tool usa graus, mas aqui não há trigonometria nele).
Nada aqui usa Loader nem arquivo externo (o Loader com PNG derrubou o Resolve): a poeira é procedural.
As texturas em powerfx/assets são instaladas à parte, para uso manual como mídia numa trilha (modo Screen).
Nas expressões do Custom Tool só valem as funções do parser dele (int, frac, if, dist, min, max...): sem floor/pow.
"""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, macro, pub, prog
from powerfx.registro import transicao, efeito, p_transicao, pico
from powerfx.transicoes import _grupo, _ctrl
from powerfx.efeitos import fx_saida

P = p_transicao()
K = prog("Saida.Start", "Saida.InDur")
QUEDA = f"iif(time<Saida.Start,0,pow(1-{K},2))"  # 1 no início, some até o fim da duração


@transicao("PFX Stretch Wipe")
def stretch_wipe():
    """Uma faixa varre da esquerda: atrás dela a imagem nova, nela a borda esticada, à frente a antiga. Força = largura."""
    t = O()
    _ctrl(t, 1.0)
    t["Troca"] = tool("Custom", {
        "NumberIn1": IE(P),
        "NumberIn2": IE("0.15*Ctrl.Forca"),  # largura da faixa esticada
        "Setup1": I("n1*(1+n2)-n2"),  # progresso 0: faixa toda fora (à esquerda); 1: tudo novo
        "RedExpression": I("if(x<s1, getr2d(x,y), if(x<s1+n2, getr1d(s1+n2,y), getr1d(x,y)))"),
        "GreenExpression": I("if(x<s1, getg2d(x,y), if(x<s1+n2, getg1d(s1+n2,y), getg1d(x,y)))"),
        "BlueExpression": I("if(x<s1, getb2d(x,y), if(x<s1+n2, getb1d(s1+n2,y), getb1d(x,y)))"),
        "AlphaExpression": I("1"),
    }, (0, 0))
    return _grupo("PFX_StretchWipe", t, "Troca", ("Troca", "Image1"), ("Troca", "Image2"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@transicao("PFX Mosaico")
def mosaico():
    """Pixela até blocos grandes, troca no meio e volta a ficar nítido."""
    t = O()
    _ctrl(t, 1.0)
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)")}, (0, 0))
    t["Pixel"] = tool("Custom", {
        "NumberIn1": IE(f"max(0.0015, 0.06*Ctrl.Forca*{pico(P)})"),
        "Intermediate1": I("if(n1<0.0016, x, (int(x/n1)+0.5)*n1)"),
        "Intermediate2": I("if(n1<0.0016, y, (int(y/(n1*w/h))+0.5)*(n1*w/h))"),
        "RedExpression": I("getr1d(i1,i2)"), "GreenExpression": I("getg1d(i1,i2)"),
        "BlueExpression": I("getb1d(i1,i2)"), "AlphaExpression": I("1"),
        "Image1": IS("Troca"),
    }, (110, 0))
    return _grupo("PFX_Mosaico", t, "Pixel", ("Troca", "Background"), ("Troca", "Foreground"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@efeito("PFX Bolinhas")
def bolinhas():
    """Imagem vira grade de bolinhas (tamanho pela luz), estilo halftone, e volta ao normal."""
    t = O()
    t["Dots"] = tool("Custom", {
        "NumberIn1": IE("Saida.Celula"),
        "NumberIn2": IE(QUEDA),
        "Intermediate1": I("(int(x/n1)+0.5)*n1"),
        "Intermediate2": I("(int(y/(n1*w/h))+0.5)*(n1*w/h)"),
        "Intermediate3": I("(getr1d(i1,i2)+getg1d(i1,i2)+getb1d(i1,i2))/3"),
        "Intermediate4": I("if(dist(x*w,y*h,i1*w,i2*h) < i3*n1*w*0.55, 1, 0)"),
        "RedExpression": I("r1*(1-n2)+getr1d(i1,i2)*i4*n2"),
        "GreenExpression": I("g1*(1-n2)+getg1d(i1,i2)*i4*n2"),
        "BlueExpression": I("b1*(1-n2)+getb1d(i1,i2)*i4*n2"),
        "AlphaExpression": I("a1"),
    }, (0, 0))
    t["Saida"] = fx_saida("Dots", {"Celula": uc_number("Tamanho da célula", 0.025, 0.005, 0.1)}, {"Celula": I(0.025)},
                          in_dur=12, pos=(110, 0))
    pubs = [pub("Saida", "Celula", "Tamanho da célula", 0.025), pub("Saida", "InDur", "Duração (frames)", 12),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_Bolinhas", t, pubs, "Saida", main_input=("Dots", "Image1"))


@efeito("PFX Pixel Stretch")
def pixel_stretch():
    """Partes claras escorrem para baixo (aproximação de pixel sorting)."""
    t = O()
    t["Orig"] = tool("Transform", {}, (0, 0))
    t["Claro"] = tool("LumaKeyer", {"Low": I(0.65), "High": I(1), "Input": IS("Orig")}, (110, 0))
    t["Escorre"] = tool("DirectionalBlur", {"Type": I(0), "Angle": I(90), "Length": IE(f"0.25*Saida.Forca*{QUEDA}"),
                                            "Input": IS("Claro")}, (220, 0))
    t["Junta"] = tool("Merge", {"Background": IS("Orig"), "Foreground": IS("Escorre"),
                                "ApplyMode": I("Screen"), "PerformDepthMerge": I(0)}, (330, 0))
    t["Saida"] = fx_saida("Junta", {"Forca": uc_number("Força", 1.0, 0, 3)}, {"Forca": I(1.0)}, in_dur=14, pos=(440, 0))
    pubs = [pub("Claro", "Low", "Limiar de luz", 0.65), pub("Saida", "Forca", "Força", 1.0),
            pub("Saida", "InDur", "Duração (frames)", 14), pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_PixelStretch", t, pubs, "Saida", main_input=("Orig", "Input"))


@efeito("PFX Ponto de Luz")
def ponto_de_luz():
    """Ponto de luz/flare que acende e apaga (hotspot)."""
    t = O()
    t["Luz"] = tool("HotSpot", {"PrimaryCenter": I((0.7, 0.7)), "PrimaryStrength": IE(f"Saida.Forca*{QUEDA}"),
                                "HotSpotSize": I(0.2)}, (0, 0))
    t["Saida"] = fx_saida("Luz", {"Forca": uc_number("Força", 1.0, 0, 2)}, {"Forca": I(1.0)},
                          in_dur=16, pos=(110, 0))
    pubs = [pub("Saida", "Forca", "Força", 1.0), pub("Luz", "PrimaryCenter", "Posição da luz", (0.7, 0.7)),
            pub("Saida", "InDur", "Duração (frames)", 16), pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_PontoDeLuz", t, pubs, "Saida", main_input=("Luz", "Input"))


@efeito("PFX Minimax")
def minimax():
    """Engorda as áreas claras em blocos (estilizado) e volta."""
    t = O()
    t["Dilata"] = tool("ErodeDilate", {"XAmount": IE(f"0.006*Saida.Forca*{QUEDA}"), "Filter": I(1)}, (0, 0))
    t["Saida"] = fx_saida("Dilata", {"Forca": uc_number("Força", 1.0, 0, 3)}, {"Forca": I(1.0)}, in_dur=10, pos=(110, 0))
    pubs = [pub("Saida", "Forca", "Força", 1.0), pub("Saida", "InDur", "Duração (frames)", 10),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_Minimax", t, pubs, "Saida", main_input=("Dilata", "Input"))


@efeito("PFX One Frame")
def one_frame():
    """1 a 2 quadros de impacto no começo do clipe: negativo, alto contraste ou branco."""
    t = O()
    ativo = "iif(time>=Saida.Start and time<Saida.Start+Saida.Quadros,1,0)"
    t["Fx"] = tool("Custom", {
        "NumberIn1": IE(ativo), "NumberIn2": IE("Saida.Modo"),
        "Intermediate1": I("(r1+g1+b1)/3"),
        "RedExpression": I("if(n1<0.5, r1, if(n2<0.5, 1-r1, if(n2<1.5, if(i1>0.5,1,0), 1)))"),
        "GreenExpression": I("if(n1<0.5, g1, if(n2<0.5, 1-g1, if(n2<1.5, if(i1>0.5,1,0), 1)))"),
        "BlueExpression": I("if(n1<0.5, b1, if(n2<0.5, 1-b1, if(n2<1.5, if(i1>0.5,1,0), 1)))"),
        "AlphaExpression": I("a1"),
    }, (0, 0))
    u = {"Quadros": uc_number("Quadros", 2, 1, 6, integer=True),
         "Modo": uc_number("Modo (0 negativo, 1 contraste, 2 branco)", 0, 0, 2, integer=True)}
    t["Saida"] = fx_saida("Fx", u, {"Quadros": I(2), "Modo": I(0)}, in_dur=0, pos=(110, 0))
    pubs = [pub("Saida", "Quadros", "Quadros", 2), pub("Saida", "Modo", "Modo (0 negativo, 1 contraste, 2 branco)", 0),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_OneFrame", t, pubs, "Saida", main_input=("Fx", "Image1"))


@efeito("PFX Poeira")
def poeira():
    """Poeira e riscos de filme por cima do clipe, procedurais (ruído limiarizado, sem arquivos), Screen, mudam a cada quadro.

    Os geradores seguem a resolução do clipe (Orig.Input.OriginalWidth/Height), não a da timeline."""
    t = O()
    t["Orig"] = tool("Transform", {}, (0, 0))
    # FastNoise XScale é frequência (maior = mais fino); o 0-20 da referência é só a faixa do slider (60 funciona ao vivo).
    # No BrightnessContrast o Gain vale antes de Low/High: Gain 0.5 apagava os riscos.
    # pontinhos: ruído fino, só os picos raros passam do limiar
    t["RuidoPo"] = tool("FastNoise", {"UseFrameFormatSettings": I(0), "Width": IE("Orig.Input.OriginalWidth"), "Height": IE("Orig.Input.OriginalHeight"), "Detail": I(2), "Contrast": I(1),
                                      "XScale": I(60), "SeetheRate": I(1),
                                      "Center": IE("Point(0.5+0.4*sin(time*97), 0.5+0.4*sin(time*61))"),
                                      "Color1Alpha": I(1)}, (0, 60))
    t["Po"] = tool("BrightnessContrast", {"Gain": I(1), "Low": I(0.78), "High": I(0.8), "Input": IS("RuidoPo")}, (110, 60))
    # riscos: ruído esticado na vertical, poucas linhas finas e mais fracas
    t["RuidoRisco"] = tool("FastNoise", {"UseFrameFormatSettings": I(0), "Width": IE("Orig.Input.OriginalWidth"), "Height": IE("Orig.Input.OriginalHeight"), "Detail": I(1), "Contrast": I(2.5),
                                         "LockXY": I(0), "XScale": I(15), "YScale": I(0.15), "SeetheRate": I(1),
                                         "Center": IE("Point(0.5+0.4*sin(time*83), 0.5)"),
                                         "Color1Alpha": I(1)}, (0, 100))
    t["Risco"] = tool("BrightnessContrast", {"Gain": I(1.0), "Low": I(0.9), "High": I(1.3),
                                             "Input": IS("RuidoRisco")}, (110, 100))
    t["Textura"] = tool("Merge", {"Background": IS("Po"), "Foreground": IS("Risco"), "ApplyMode": I("Screen"),
                                  "PerformDepthMerge": I(0)}, (220, 80))
    t["Junta"] = tool("Merge", {"Background": IS("Orig"), "Foreground": IS("Textura"), "ApplyMode": I("Screen"),
                                "Blend": IE("Saida.Forca"), "PerformDepthMerge": I(0)}, (330, 0))
    t["Saida"] = fx_saida("Junta", {"Forca": uc_number("Intensidade", 0.6, 0, 1)}, {"Forca": I(0.6)}, in_dur=0, pos=(440, 0))
    return macro("PFX_Poeira", t, [pub("Saida", "Forca", "Intensidade", 0.6)], "Saida", main_input=("Orig", "Input"))


@efeito("PFX Partículas")
def particulas():
    """Faíscas que cruzam a tela (pEmitter -> pRender 2D), por cima do clipe; já existem desde o primeiro quadro.

    O pRender segue a resolução do clipe (Orig.Input.OriginalWidth/Height). ParticleStyle.Size não é normalizado
    (1.2 em tela 4K; 0.8 ficava pequeno)."""
    t = O()
    t["Orig"] = tool("Transform", {}, (0, 0))
    t["Emissor"] = tool("pEmitter", {"Number": I(6), "Lifespan": I(45), "LifespanVariance": I(15),
                                     "Velocity": I(0.25), "VelocityVariance": I(0.15),
                                     "Angle": I(200), "AngleVariance": I(35),
                                     "Style": I("ParticleStyleBlob"), "ParticleStyle.Size": I(1.2),
                                     "ParticleStyle.SizeVariance": I(0.6),
                                     "ParticleStyle.Red": I(1), "ParticleStyle.Green": I(0.85),
                                     "ParticleStyle.Blue": I(0.5), "ParticleStyle.Glow": I(0.4),
                                     "Region": I("RectRgn"), "RectRgn.Width": I(1), "RectRgn.Height": I(1)}, (0, 60))
    t["Render"] = tool("pRender", {"OutputMode": I("TwoD"), "UseFrameFormatSettings": I(0), "Width": IE("Orig.Input.OriginalWidth"), "Height": IE("Orig.Input.OriginalHeight"),
                                   "PreGenerateFrames": I(60), "AutomaticPreRoll": I(1),
                                   "Input": IS("Emissor")}, (110, 60))
    t["Brilho"] = tool("SoftGlow", {"Gain": I(2), "Threshold": I(0), "Input": IS("Render")}, (220, 60))
    t["Junta"] = tool("Merge", {"Background": IS("Orig"), "Foreground": IS("Brilho"), "ApplyMode": I("Screen"),
                                "PerformDepthMerge": I(0)}, (330, 0))
    t["Saida"] = fx_saida("Junta", None, None, in_dur=0, pos=(440, 0))
    pubs = [pub("Emissor", "Number", "Quantidade", 6), pub("Emissor", "Velocity", "Velocidade", 0.25)]
    return macro("PFX_Particulas", t, pubs, "Saida", main_input=("Orig", "Input"))
