"""Transições POWER FX (estilo viral). Background = clipe que sai, Foreground = clipe que entra.

Cada transição troca de clipe no meio (p = 0.5) escondida pelo movimento/brilho.
"""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, macro, pub
from powerfx.registro import transicao, p_transicao, pico

NOMES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]
P = p_transicao()
# antes do meio: 0..1 ; depois do meio: 0..1
P_SAI = f"min({P}*2,1)"
P_ENTRA = f"max({P}*2-1,0)"


def _grupo(nome_macro, t, saida, entrada_a, entrada_b, pubs):
    """Macro de transição: GroupOperator com MainInput1/2 ligados às duas pontas."""
    corpo = macro(nome_macro, t, pubs, saida, kind="GroupOperator")
    mains = (
        f'\n\t\t\t\tMainInput1 = InstanceInput {{ SourceOp = "{entrada_a[0]}", Source = "{entrada_a[1]}", }},'
        f'\n\t\t\t\tMainInput2 = InstanceInput {{ SourceOp = "{entrada_b[0]}", Source = "{entrada_b[1]}", }},'
    )
    return corpo.replace("Inputs = ordered() {", "Inputs = ordered() {" + mains, 1)


def _ctrl(t, forca_padrao, nome_forca="Força"):
    """Ferramenta neutra que guarda os controles publicados (Forca)."""
    u = O()
    u["Forca"] = uc_number(nome_forca, forca_padrao, 0, 2)
    t["Ctrl"] = tool("Transform", {"Forca": I(forca_padrao)}, (0, 80), user=u)


@transicao("PFX Whip Pan")
def whip_pan():
    t = O()
    _ctrl(t, 1.0)
    t["SaiXf"] = tool("Transform", {"Center": IE(f"Point(0.5-1.2*Ctrl.Forca*pow({P_SAI},2), 0.5)"), "Edges": I(3)}, (0, 0))
    t["SaiBlur"] = tool("DirectionalBlur", {"Type": I(0), "Length": IE(f"0.12*Ctrl.Forca*{pico(P_SAI)}"), "Input": IS("SaiXf")}, (110, 0))
    t["EntraXf"] = tool("Transform", {"Center": IE(f"Point(0.5+1.2*Ctrl.Forca*pow(1-{P_ENTRA},2), 0.5)"), "Edges": I(3)}, (0, 40))
    t["EntraBlur"] = tool("DirectionalBlur", {"Type": I(0), "Length": IE(f"0.12*Ctrl.Forca*{pico(P_ENTRA)}"), "Input": IS("EntraXf")}, (110, 40))
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)"), "Background": IS("SaiBlur"), "Foreground": IS("EntraBlur")}, (220, 20))
    return _grupo("PFX_WhipPan", t, "Troca", ("SaiXf", "Input"), ("EntraXf", "Input"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@transicao("PFX Zoom Through")
def zoom_through():
    t = O()
    _ctrl(t, 1.0)
    t["SaiXf"] = tool("Transform", {"Size": IE(f"1+2.5*Ctrl.Forca*pow({P_SAI},3)"), "Edges": I(3)}, (0, 0))
    t["SaiBlur"] = tool("DirectionalBlur", {"Type": I(3), "Length": IE(f"0.15*Ctrl.Forca*{P_SAI}"), "Input": IS("SaiXf")}, (110, 0))
    t["EntraXf"] = tool("Transform", {"Size": IE(f"0.35+0.65*(1-pow(1-{P_ENTRA},3))"), "Edges": I(3)}, (0, 40))
    t["EntraBlur"] = tool("DirectionalBlur", {"Type": I(3), "Length": IE(f"0.15*Ctrl.Forca*(1-{P_ENTRA})"), "Input": IS("EntraXf")}, (110, 40))
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)"), "Background": IS("SaiBlur"), "Foreground": IS("EntraBlur")}, (220, 20))
    return _grupo("PFX_ZoomThrough", t, "Troca", ("SaiXf", "Input"), ("EntraXf", "Input"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@transicao("PFX Flash Branco")
def flash_branco():
    t = O()
    _ctrl(t, 1.0, "Intensidade")
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)")}, (0, 0))
    t["Luz"] = tool("BrightnessContrast", {"Gain": IE(f"1+6*Ctrl.Forca*pow({pico(P)},3)"),
                                            "Input": IS("Troca")}, (110, 0))
    t["Brilho"] = tool("SoftGlow", {"Gain": IE(f"3*Ctrl.Forca*{pico(P)}"), "Input": IS("Luz")}, (220, 0))
    return _grupo("PFX_FlashBranco", t, "Brilho", ("Troca", "Background"), ("Troca", "Foreground"),
                  [pub("Ctrl", "Forca", "Intensidade", 1.0)])


@transicao("PFX Glitch RGB")
def glitch_rgb():
    t = O()
    _ctrl(t, 1.0)
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)")}, (0, 0))
    # deslocamento por faixas horizontais (rand por faixa) + separação de canais
    t["Glitch"] = tool("Custom", {
        "NumberIn1": IE(f"0.04*Ctrl.Forca*{pico(P)}"),
        "NumberIn2": IE("floor(time/2)"),
        "Intermediate1": I("n1*(rands(floor(y*24), n2, 7)*2-1)*iif(rands(floor(y*24),n2,3)>0.6,1,0.15)"),
        "RedExpression": I("getr1d(x+i1+n1*0.6, y)"),
        "GreenExpression": I("getg1d(x+i1, y)"),
        "BlueExpression": I("getb1d(x+i1-n1*0.6, y)"),
        "AlphaExpression": I("a1"),
        "Image1": IS("Troca"),
    }, (110, 0))
    return _grupo("PFX_GlitchRGB", t, "Glitch", ("Troca", "Background"), ("Troca", "Foreground"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@transicao("PFX Spin")
def spin():
    t = O()
    _ctrl(t, 1.0)
    t["SaiXf"] = tool("Transform", {"Angle": IE(f"-180*Ctrl.Forca*pow({P_SAI},2)"),
                                    "Size": IE(f"1+0.3*{P_SAI}"), "Edges": I(3)}, (0, 0))
    t["SaiBlur"] = tool("DirectionalBlur", {"Type": I(1), "Length": IE(f"0.08*Ctrl.Forca*{pico(P_SAI)}"), "Input": IS("SaiXf")}, (110, 0))
    t["EntraXf"] = tool("Transform", {"Angle": IE(f"180*Ctrl.Forca*pow(1-{P_ENTRA},2)"),
                                      "Size": IE(f"1.3-0.3*{P_ENTRA}"), "Edges": I(3)}, (0, 40))
    t["EntraBlur"] = tool("DirectionalBlur", {"Type": I(1), "Length": IE(f"0.08*Ctrl.Forca*{pico(P_ENTRA)}"), "Input": IS("EntraXf")}, (110, 40))
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"iif({P}<0.5,0,1)"), "Background": IS("SaiBlur"), "Foreground": IS("EntraBlur")}, (220, 20))
    return _grupo("PFX_Spin", t, "Troca", ("SaiXf", "Input"), ("EntraXf", "Input"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@transicao("PFX Slide Blur")
def slide_blur():
    t = O()
    _ctrl(t, 1.0)
    desloc = f"(1-pow(1-{P},4))"  # sai rápido, assenta suave
    t["SaiXf"] = tool("Transform", {"Center": IE(f"Point(0.5, 0.5+{desloc})"), "Edges": I(0)}, (0, 0))
    t["EntraXf"] = tool("Transform", {"Center": IE(f"Point(0.5, {desloc}-0.5)"), "Edges": I(0)}, (0, 40))
    t["Junta"] = tool("Merge", {"Background": IS("SaiXf"), "Foreground": IS("EntraXf"), "PerformDepthMerge": I(0)}, (110, 20))
    t["Blur"] = tool("DirectionalBlur", {"Type": I(0), "Angle": I(90),
                                         "Length": IE(f"0.1*Ctrl.Forca*pow(1-{P},3)*iif({P}>0,1,0)"),
                                         "Input": IS("Junta")}, (220, 20))
    return _grupo("PFX_SlideBlur", t, "Blur", ("SaiXf", "Input"), ("EntraXf", "Input"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])
