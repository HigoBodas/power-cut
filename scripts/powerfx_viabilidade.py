"""Viabilidade POWER FX. Rodar com o ambiente do Resolve:
RESOLVE_SCRIPT_API=... RESOLVE_SCRIPT_LIB=... PYTHONPATH=$RESOLVE_SCRIPT_API/Modules python3 scripts/powerfx_viabilidade.py <video.mp4>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from powerfx.hmlua import O, I, IE, IS, tool, macro  # noqa: E402
from powerfx.comp import efeito_para_comp  # noqa: E402
from powerfx.instalar import RESOLVE_EDIT  # noqa: E402
from powerfx.registro import p_transicao, pico  # noqa: E402

import DaVinciResolveScript as dvr  # noqa: E402

TRANS = "PFX Teste Flash"
EFEITO = "PFX Teste Zoom"


def transicao_teste():
    p = p_transicao()
    t = O()
    t["Mix"] = tool("Dissolve", {"Mix": IE(f"iif({p}<0.5,0,1)")}, (0, 0))
    t["Luz"] = tool("BrightnessContrast", {"Gain": IE(f"1+4*{pico(p)}"), "Input": IS("Mix")}, (110, 0))
    corpo = macro("PFX_TesteFlash", t, [], "Luz", kind="GroupOperator")
    return corpo.replace(
        "Inputs = ordered() {",
        'Inputs = ordered() {\n\t\t\t\tMainInput1 = InstanceInput { SourceOp = "Mix", Source = "Background", },'
        '\n\t\t\t\tMainInput2 = InstanceInput { SourceOp = "Mix", Source = "Foreground", },', 1)


def efeito_teste():
    t = O()
    t["Xf"] = tool("Transform", {"Size": IE("1+0.3*min(time/12,1)"), "Edges": I(3)}, (0, 0))
    return macro("PFX_TesteZoom", t, [], "Xf", main_input=("Xf", "Input"))


def main(video):
    os.makedirs(os.path.join(RESOLVE_EDIT, "Transitions", "POWER FX"), exist_ok=True)
    open(os.path.join(RESOLVE_EDIT, "Transitions", "POWER FX", TRANS + ".setting"), "w").write(transicao_teste())
    comp_path = "/tmp/pfx_teste_zoom.comp"
    open(comp_path, "w").write(efeito_para_comp(efeito_teste(), "PFX_TesteZoom"))

    resolve = dvr.scriptapp("Resolve")
    pm = resolve.GetProjectManager()
    proj = pm.LoadProject("POWER FX - Testes") or pm.CreateProject("POWER FX - Testes")
    mp = proj.GetMediaPool()
    clip = mp.ImportMedia([video])[0]
    fps = float(clip.GetClipProperty("FPS") or 24)
    tl = mp.CreateEmptyTimeline("viabilidade")
    proj.SetCurrentTimeline(tl)
    n = int(fps * 2)
    itens = mp.AppendToTimeline([
        {"mediaPoolItem": clip, "startFrame": 0, "endFrame": n},
        {"mediaPoolItem": clip, "startFrame": n * 2, "endFrame": n * 3},
    ])
    r = {}
    tr = itens[0].AddTransition({"type": TRANS, "category": "fusion", "position": "end",
                                 "alignment": "center", "duration": 12})
    r["transicao_fusion"] = tr is not None
    if tr is None:
        tr2 = itens[0].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "end",
                                      "alignment": "center", "duration": 12})
        r["transicao_simples"] = tr2 is not None
    fc = itens[1].ImportFusionComp(comp_path)
    r["importfusioncomp"] = fc is not None
    if fc is not None:
        nomes = [t.Name for t in fc.GetToolList(False).values()]
        r["ferramentas_comp"] = nomes
    dup = tl.DuplicateTimeline("viabilidade · copia")
    r["duplicar"] = dup is not None and len(dup.GetItemListInTrack("video", 1) or []) >= 2
    print(r)


if __name__ == "__main__":
    main(sys.argv[1])
