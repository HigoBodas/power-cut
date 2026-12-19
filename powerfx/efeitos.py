"""Efeitos de câmera POWER FX (portados do HIGO MOTION) e Card Polaroid.

Cada função devolve o texto do .setting. Todos começam no 'Início (frame)' do clipe.
Expressões do Fusion: trigonometria em radianos.
"""
from powerfx.hmlua import *  # noqa: F401,F403
from powerfx.registro import efeito, COR


def fx_saida(src, extra_user=None, extra_inputs=None, in_dur=10, out_dur=0, pos=(600, 0)):
    """Transform final dos efeitos: passa a imagem adiante e guarda os controles."""
    u = O()
    u["InDur"] = uc_number("Duração (frames)", in_dur, 0, 90, integer=True)
    u["OutDur"] = uc_number("Saída (frames)", out_dur, 0, 90, integer=True)
    u["Start"] = uc_number("Início (frame)", 0, 0, 300, integer=True)
    u["Pin"] = uc_number("pin", 0, visible=False)
    u["Pout"] = uc_number("pout", 0, visible=False)
    if extra_user:
        u.update(extra_user)
    d = {
        "Input": IS(src),
        "InDur": I(in_dur), "OutDur": I(out_dur), "Start": I(0),
        "Pin": IE(prog("Saida.Start", "Saida.InDur")),
        "Pout": IE(prog("comp.RenderEnd-Saida.OutDur", "Saida.OutDur")),
    }
    if extra_inputs:
        d.update(extra_inputs)
    return tool("Transform", d, pos, user=u)


PIVOT = "Point(Xf.Pivot.X, Xf.Pivot.Y)"


@efeito("PFX Zoom Punch")
def zoom_punch():
    """Zoom rápido com sobressalto (1 -> 1.3, passa um pouco e assenta) e rastro radial."""
    t = O()
    t["Xf"] = tool("Transform", {
        "Pivot": I((0.5, 0.5)),
        "Size": IE(f"(1+(Saida.Zoom-1)*{e_out_back('Saida.Pin', 1.4)})"),
        "Edges": I(3),
    }, (0, 0))
    t["ZoomBlur"] = tool("DirectionalBlur", {
        "Type": I(3), "Center": IE(PIVOT),
        "Length": IE("Saida.MBlur*iif(Saida.Pin>0 and Saida.Pin<1, pow(1-Saida.Pin,2), 0)"),
        "Input": IS("Xf"),
    }, (110, 0))
    t["Saida"] = fx_saida("ZoomBlur",
                          {"Zoom": uc_number("Zoom", 1.3, 1, 3), "MBlur": uc_number("Rastro de movimento", 0.04, 0, 0.2)},
                          {"Zoom": I(1.3), "MBlur": I(0.04)}, in_dur=8, pos=(220, 0))
    pubs = [
        pub("Saida", "Zoom", "Zoom", 1.3),
        pub("Xf", "Pivot", "Ponto do zoom", (0.5, 0.5)),
        pub("Saida", "InDur", "Duração (frames)", 8),
        pub("Saida", "Start", "Início (frame)", 0),
        pub("Saida", "MBlur", "Rastro de movimento", 0.04),
    ]
    return macro("PFX_ZoomPunch", t, pubs, "Saida", main_input=("Xf", "Input"))


@efeito("PFX Push-In Lento")
def zoom_lento():
    """Aproximação lenta e contínua durante o clipe todo (ou afastamento, se o final < inicial)."""
    t = O()
    p = ("min(max((time-Saida.Start)/max(iif(Saida.InDur>0,Saida.InDur,comp.RenderEnd-Saida.Start),1),0),1)")
    t["Xf"] = tool("Transform", {
        "Pivot": I((0.5, 0.5)),
        "Size": IE(f"Saida.Z0+(Saida.Z1-Saida.Z0)*iif(Saida.Suave>0.5,{e_in_out(p)},{p})"),
        "Edges": I(3),
    }, (0, 0))
    t["Saida"] = fx_saida("Xf",
                          {"Z0": uc_number("Zoom inicial", 1.0, 0.5, 2), "Z1": uc_number("Zoom final", 1.12, 0.5, 2),
                           "Suave": uc_check("Suavizar começo e fim", 1)},
                          {"Z0": I(1.0), "Z1": I(1.12), "Suave": I(1)}, in_dur=0, pos=(110, 0))
    pubs = [
        pub("Saida", "Z0", "Zoom inicial", 1.0),
        pub("Saida", "Z1", "Zoom final", 1.12),
        pub("Xf", "Pivot", "Ponto do zoom", (0.5, 0.5)),
        pub("Saida", "Suave", "Suavizar começo e fim", 1),
        pub("Saida", "InDur", "Duração (frames)", 0),
        pub("Saida", "Start", "Início (frame)", 0),
    ]
    return macro("PFX_ZoomLento", t, pubs, "Saida", main_input=("Xf", "Input"))


@efeito("PFX Tremor")
def tremor():
    """Tremor de câmera que começa forte e morre (impacto de palavra ou batida)."""
    t = O()
    k = prog("Saida.Start", "Saida.InDur")
    t["Shake"] = tool("CameraShake", {
        "XDeviation": IE("Saida.Forca"), "YDeviation": IE("Saida.Forca"),
        "RotationDeviation": IE("Saida.Forca*0.4"),
        "Speed": IE("Saida.Vel"),
        "OverallStrength": IE(f"iif(time<Saida.Start,0,pow(1-{k},2))"),
        "Edges": I(3),
    }, (0, 0))
    t["Saida"] = fx_saida("Shake",
                          {"Forca": uc_number("Força", 0.25, 0, 1), "Vel": uc_number("Velocidade", 0.85, 0, 1)},
                          {"Forca": I(0.25), "Vel": I(0.85)}, in_dur=15, pos=(110, 0))
    pubs = [
        pub("Saida", "Forca", "Força", 0.25),
        pub("Saida", "InDur", "Duração (frames)", 15),
        pub("Saida", "Start", "Início (frame)", 0),
        pub("Saida", "Vel", "Velocidade", 0.85),
    ]
    return macro("PFX_Tremor", t, pubs, "Saida", main_input=("Shake", "Input"))


@efeito("PFX Flash Exposição")
def flash():
    """Estoura a luz na entrada e/ou na saída do clipe (transição dos vídeos de carro)."""
    t = O()
    fl = f"(Saida.FIn*(1-{e_out_cubic('Saida.Pin')})*iif(Saida.InDur>0,1,0)+Saida.FOut*{e_in_cubic('Saida.Pout')})"
    t["Luz"] = tool("BrightnessContrast", {
        "Gain": IE("1+Saida.Forca*Saida.Fl"),
        "Lift": IE("0.15*Saida.Fl"),
        "Saturation": IE("1-0.5*Saida.Fl"),
    }, (0, 0))
    t["Brilho"] = tool("SoftGlow", {
        "Threshold": I(0.4), "Gain": IE("3*Saida.Fl"), "XGlowSize": I(30),
        "Blend": IE("min(Saida.Fl*1.2,1)"),
        "Input": IS("Luz"),
    }, (110, 0))
    t["Saida"] = fx_saida("Brilho",
                          {"Forca": uc_number("Intensidade", 3, 0, 8), "FIn": uc_check("Flash na entrada", 1),
                           "FOut": uc_check("Flash na saída", 0), "Fl": uc_number("fl", 0, visible=False)},
                          {"Forca": I(3), "FIn": I(1), "FOut": I(0), "Fl": IE(fl)}, in_dur=8, out_dur=6, pos=(220, 0))
    pubs = [
        pub("Saida", "Forca", "Intensidade", 3),
        pub("Saida", "FIn", "Flash na entrada", 1),
        pub("Saida", "InDur", "Duração (frames)", 8),
        pub("Saida", "Start", "Início (frame)", 0),
        pub("Saida", "FOut", "Flash na saída", 0),
        pub("Saida", "OutDur", "Saída (frames)", 6),
    ]
    return macro("PFX_Flash", t, pubs, "Saida", main_input=("Luz", "Input"))


CAMERA = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Push-In Lento", "PFX Blur de Velocidade"]


@efeito("PFX RGB Split")
def rgb_split():
    """Separa os canais no começo do clipe e volta ao normal (batida, impacto)."""
    k = prog("Saida.Start", "Saida.InDur")
    t = O()
    t["Split"] = tool("Custom", {
        "NumberIn1": IE(f"Saida.Forca*iif(time<Saida.Start,0,pow(1-{k},2))"),
        "RedExpression": I("getr1d(x+0.02*n1, y)"),
        "GreenExpression": I("g1"),
        "BlueExpression": I("getb1d(x-0.02*n1, y)"),
        "AlphaExpression": I("a1"),
    }, (0, 0))
    t["Saida"] = fx_saida("Split", {"Forca": uc_number("Força", 1.0, 0, 3)}, {"Forca": I(1.0)}, in_dur=10, pos=(110, 0))
    pubs = [pub("Saida", "Forca", "Força", 1.0), pub("Saida", "InDur", "Duração (frames)", 10),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_RGBSplit", t, pubs, "Saida", main_input=("Split", "Image1"))


@efeito("PFX Blur de Velocidade")
def blur_velocidade():
    """Rastro de velocidade que entra forte e some, com leve esticada (speed ramp visual)."""
    k = prog("Saida.Start", "Saida.InDur")
    forca = f"Saida.Forca*iif(time<Saida.Start,0,pow(1-{k},3))"
    t = O()
    t["Xf"] = tool("Transform", {"Size": IE(f"1+0.08*{forca}"), "Edges": I(3)}, (0, 0))
    t["Rastro"] = tool("DirectionalBlur", {"Type": I(2), "Angle": IE("Saida.Angulo"),
                                           "Length": IE(f"0.06*{forca}"), "Input": IS("Xf")}, (110, 0))
    t["Saida"] = fx_saida("Rastro", {"Forca": uc_number("Força", 1.0, 0, 3), "Angulo": uc_number("Direção (graus)", 0, 0, 360)},
                          {"Forca": I(1.0), "Angulo": I(0)}, in_dur=12, pos=(220, 0))
    pubs = [pub("Saida", "Forca", "Força", 1.0), pub("Saida", "Angulo", "Direção (graus)", 0),
            pub("Saida", "InDur", "Duração (frames)", 12), pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_BlurVelocidade", t, pubs, "Saida", main_input=("Xf", "Input"))


@efeito("PFX Card Polaroid")
def card_polaroid():
    """O clipe vira foto com moldura branca, inclinada, que entra deslizando e quica (técnica Pop Rabisco)."""
    k = prog("Saida.Start", "Saida.InDur")
    t = O()
    # O Merge põe o primeiro plano no tamanho nativo em pixels: a foto é encaixada no quadro do formato da timeline.
    t["Foto"] = tool("Transform", {
        "Size": IE("Saida.Escala*min(Fundo.Width/self.Input.OriginalWidth, Fundo.Height/self.Input.OriginalHeight)"),
        "Edges": I(0)}, (0, 0))
    # Moldura: fundo branco com a proporção real do clipe (+ borda), na mesma escala da foto.
    t["Branco"] = tool("Background", {
        "TopLeftRed": I(1), "TopLeftGreen": I(1), "TopLeftBlue": I(1), "TopLeftAlpha": I(1),
        "UseFrameFormatSettings": I(0),
        "Width": IE("Foto.Input.OriginalWidth+0.08*min(Foto.Input.OriginalWidth,Foto.Input.OriginalHeight)"),
        "Height": IE("Foto.Input.OriginalHeight+0.08*min(Foto.Input.OriginalWidth,Foto.Input.OriginalHeight)"),
    }, (0, 60))
    t["Moldura"] = tool("Transform", {"Size": IE("Foto.Size"), "Center": I((0.5, 0.5)),
                                      "Input": IS("Branco")}, (110, 60))
    t["Sombra"] = tool("Shadow", {"ShadowOffset": I((0.505, 0.49)), "Softness": I(0.03), "Alpha": I(0.45),
                                  "Input": IS("Moldura")}, (220, 60))
    t["Cartao"] = tool("Merge", {"Background": IS("Sombra"), "Foreground": IS("Foto"), "PerformDepthMerge": I(0)}, (220, 0))
    t["Fundo"] = tool("Background", {"TopLeftRed": IE("Saida.FR"), "TopLeftGreen": IE("Saida.FG"), "TopLeftBlue": IE("Saida.FB"),
                                     "TopLeftAlpha": I(1), "UseFrameFormatSettings": I(1)}, (330, 60))
    t["Mov"] = tool("Transform", {
        "Center": IE(f"Point(0.5+Saida.DX*(1-{e_out_back(k, 1.6)}), 0.5)"),
        "Angle": IE(f"Saida.Giro+Saida.DX*20*(1-{e_out_back(k, 1.6)})"),
        "Input": IS("Cartao"),
    }, (330, 0))
    t["Final"] = tool("Merge", {"Background": IS("Fundo"), "Foreground": IS("Mov"), "PerformDepthMerge": I(0)}, (440, 0))
    azul = COR["azul"]
    t["Saida"] = fx_saida("Final", {
        "Escala": uc_number("Tamanho da foto", 0.72, 0.3, 1), "Giro": uc_number("Inclinação", -6, -30, 30),
        "DX": uc_number("Entrar de (lado)", 1.1, -1.5, 1.5),
        "FR": uc_number("Fundo R", azul[0]), "FG": uc_number("Fundo G", azul[1]), "FB": uc_number("Fundo B", azul[2]),
    }, {"Escala": I(0.72), "Giro": I(-6), "DX": I(1.1), "FR": I(azul[0]), "FG": I(azul[1]), "FB": I(azul[2])},
        in_dur=14, pos=(550, 0))
    pubs = [pub("Saida", "Escala", "Tamanho da foto", 0.72), pub("Saida", "Giro", "Inclinação", -6),
            pub("Saida", "DX", "Entrar de (lado)", 1.1), pub("Saida", "InDur", "Duração (frames)", 14),
            pub("Saida", "Start", "Início (frame)", 0),
            pub("Saida", "FR", "Cor do fundo", azul[0], group=1), pub("Saida", "FG", "Cor do fundo", azul[1], group=1),
            pub("Saida", "FB", "Cor do fundo", azul[2], group=1)]
    return macro("PFX_CardPolaroid", t, pubs, "Saida", main_input=("Foto", "Input"))
