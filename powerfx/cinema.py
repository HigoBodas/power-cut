"""Cinema Evento: desfoque de lente, foco que revela, câmera na mão, grão e vinheta.

Expressões do Fusion: trigonometria em radianos.
"""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, macro, pub, prog, e_out_cubic
from powerfx.registro import transicao, efeito, titulo, p_transicao, pico
from powerfx.transicoes import _grupo, _ctrl, P_SAI, P_ENTRA
from powerfx.efeitos import fx_saida

P = p_transicao()


@transicao("PFX Desfoque Rack")
def desfoque_rack():
    """Sai desfocando com leve zoom e brilho, entra focando (rack focus)."""
    t = O()
    _ctrl(t, 1.0)
    t["SaiBlur"] = tool("Blur", {"XBlurSize": IE(f"40*Ctrl.Forca*pow({P_SAI},2)")}, (0, 0))
    t["SaiXf"] = tool("Transform", {"Size": IE(f"1+0.06*{P_SAI}"), "Edges": I(3), "Input": IS("SaiBlur")}, (110, 0))
    t["EntraBlur"] = tool("Blur", {"XBlurSize": IE(f"40*Ctrl.Forca*pow(1-{P_ENTRA},2)")}, (0, 40))
    t["EntraXf"] = tool("Transform", {"Size": IE(f"1.06-0.06*{P_ENTRA}"), "Edges": I(3), "Input": IS("EntraBlur")}, (110, 40))
    t["Troca"] = tool("Dissolve", {"Mix": IE(f"min(max(({P}-0.4)/0.2,0),1)"),
                                   "Background": IS("SaiXf"), "Foreground": IS("EntraXf")}, (220, 20))
    t["Halo"] = tool("SoftGlow", {"Gain": IE(f"1.2*Ctrl.Forca*{pico(P)}"), "Threshold": I(0.6), "Input": IS("Troca")}, (330, 20))
    return _grupo("PFX_DesfoqueRack", t, "Halo", ("SaiBlur", "Input"), ("EntraBlur", "Input"),
                  [pub("Ctrl", "Forca", "Força", 1.0)])


@efeito("PFX Foco Revelação")
def foco_revelacao():
    """Começa desfocado e um pouco mais perto, e entra em foco (abertura de cena)."""
    k = prog("Saida.Start", "Saida.InDur")
    t = O()
    t["Xf"] = tool("Transform", {"Size": IE(f"1+0.1*(1-{e_out_cubic(k)})"), "Edges": I(3)}, (0, 0))
    t["Desfoque"] = tool("Blur", {"XBlurSize": IE(f"Saida.Blur0*(1-{e_out_cubic(k)})"), "Input": IS("Xf")}, (110, 0))
    t["Saida"] = fx_saida("Desfoque", {"Blur0": uc_number("Desfoque inicial", 35, 0, 100)}, {"Blur0": I(35)},
                          in_dur=20, pos=(220, 0))
    pubs = [pub("Saida", "Blur0", "Desfoque inicial", 35), pub("Saida", "InDur", "Duração (frames)", 20),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_FocoRevelacao", t, pubs, "Saida", main_input=("Xf", "Input"))


@efeito("PFX Câmera na Mão")
def camera_na_mao():
    """Deriva suave e contínua, como câmera no ombro (para planos parados)."""
    t = O()
    t["Shake"] = tool("CameraShake", {
        "XDeviation": IE("0.15*Saida.Forca"), "YDeviation": IE("0.12*Saida.Forca"),
        "RotationDeviation": IE("0.05*Saida.Forca"), "Speed": I(0.12), "OverallStrength": IE("Saida.Forca"),
        "Edges": I(3),
    }, (0, 0))
    t["Zoom"] = tool("Transform", {"Size": I(1.05), "Input": IS("Shake")}, (110, 0))
    t["Saida"] = fx_saida("Zoom", {"Forca": uc_number("Força", 0.5, 0, 2)}, {"Forca": I(0.5)}, in_dur=0, pos=(220, 0))
    return macro("PFX_CameraNaMao", t, [pub("Saida", "Forca", "Força", 0.5)], "Saida", main_input=("Shake", "Input"))


@titulo("PFX Grão e Vinheta")
def grao_vinheta():
    """Camada para pôr por cima de tudo (modo Overlay/Screen): grão animado e vinheta."""
    t = O()
    t["Grao"] = tool("FastNoise", {"UseFrameFormatSettings": I(1), "Detail": I(10), "XScale": I(60),
                                   "SeetheRate": I(2), "Contrast": I(2.5)}, (0, 0))
    t["GraoA"] = tool("BrightnessContrast", {"Alpha": I(1), "Gain": IE("Saida.Grao"), "Input": IS("Grao")}, (110, 0))
    t["Vinheta"] = tool("EllipseMask", {"Width": I(1.3), "Height": I(1.3), "SoftEdge": I(0.35), "Invert": I(1)}, (0, 60))
    t["Preto"] = tool("Background", {"UseFrameFormatSettings": I(1), "TopLeftAlpha": IE("Saida.Vin"),
                                     "EffectMask": IS("Vinheta", "Mask")}, (110, 60))
    t["Junta"] = tool("Merge", {"Background": IS("GraoA"), "Foreground": IS("Preto"), "PerformDepthMerge": I(0)}, (220, 0))
    u = O({"Grao": uc_number("Grão", 0.12, 0, 0.5), "Vin": uc_number("Vinheta", 0.55, 0, 1)})
    t["Saida"] = tool("Transform", {"Input": IS("Junta"), "Grao": I(0.12), "Vin": I(0.55)}, (330, 0), user=u)
    return macro("PFX_GraoVinheta", t, [pub("Saida", "Grao", "Grão", 0.12), pub("Saida", "Vin", "Vinheta", 0.55)], "Saida")
