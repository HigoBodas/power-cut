# Acabamento POWER FX — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Biblioteca POWER FX (6 transições, 6 efeitos de câmera, pacote Pop Rabisco) instalada no DaVinci e um botão **Acabamento** no Power Cut que aplica transições e efeitos numa cópia da timeline aberta.

**Architecture:** Um gerador Python (`powerfx/`, herdado do gerador HIGO MOTION) escreve os `.setting` (biblioteca) e `.comp` (efeitos aplicáveis por script) e instala em `~/Library/.../Fusion/Templates/Edit/`. No motor, `hypecut/finishing/` tem um planejador puro (regras → lista de ações), um medidor de energia e um aplicador que usa a API do Resolve 21.2.1. A ponte `bridge.py` expõe `finishing_plan`/`finishing_apply` e a interface Electron ganha a aba Acabamento.

**Tech Stack:** Python 3.12 (pytest), macros Lua do Fusion, API de scripting do DaVinci Resolve Studio 21.2.1 (`DaVinciResolveScript`), Electron 33 (HTML/CSS/JS puro).

**Spec:** `docs/superpowers/specs/2026-12-19-acabamento-power-fx-design.md`

## Global Constraints

- DaVinci Resolve **Studio 21.2.1**, macOS Apple Silicon; Python em `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`.
- Pasta de templates do usuário: `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/{Transitions,Effects,Titles}/POWER FX`.
- **Nunca** testar no projeto de cliente (ex.: "MAYCK - CAMARA"). Testes no Resolve só no projeto `POWER FX - Testes`. Trocar de projeto no Resolve exige o OK do Higo no chat antes (fecha o projeto aberto).
- A timeline original nunca é alterada: o aplicador sempre trabalha numa cópia `<nome> · Acabamento`.
- Nomes dos itens começam com `PFX ` (ex.: `PFX Whip Pan`). Textos da interface em português.
- Cores padrão: azul `#0643b1`, azul claro `#5ec6ff`, laranja `#ff8a1f`, branco `#ffffff`. Fontes: Poppins ExtraBold/Black (títulos), Inter (apoio).
- Nenhuma arte, texto ou marca do post de referência (@bragamotion) entra: só a técnica.
- Testes: `HYPECUT_SKIP_GUI_TESTS=1 python3 -m pytest -q` deve passar ao fim de cada tarefa (hoje: 73 passam, 12 pulados).
- Cada tarefa termina com commit (mensagem em português) com a linha `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

---

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `powerfx/__init__.py` | vazio (pacote) |
| `powerfx/hmlua.py` | serializador Lua (cópia do HIGO MOTION, sem mudança) |
| `powerfx/registro.py` | registro dos itens (`TRANSICOES`, `EFEITOS`, `TITULOS`), cores, utilitários comuns |
| `powerfx/transicoes.py` | as 6 transições |
| `powerfx/efeitos.py` | os 6 efeitos de câmera + Card Polaroid |
| `powerfx/pop_rabisco.py` | títulos Pop Rabisco (Palavra Pop, Palavra Partida, Número Destaque, Faixa Revelação, 6 Rabiscos) |
| `powerfx/comp.py` | transforma um efeito em `.comp` (MediaIn1 → efeito → MediaOut1) |
| `powerfx/instalar.py` | gera tudo em `powerfx/saida/` e instala no DaVinci; `python3 -m powerfx.instalar` |
| `hypecut/finishing/__init__.py` | vazio |
| `hypecut/finishing/planner.py` | regras do planejador (puro) |
| `hypecut/finishing/energy.py` | energia por clipe |
| `hypecut/finishing/applier.py` | duplica a timeline e aplica o plano |
| `bridge.py` | métodos `finishing_plan`, `finishing_apply` |
| `renderer/index.html`, `renderer/scripts/finishing.js`, `renderer/styles/screens.css`, `preload.js`, `main.js` | aba Acabamento |
| `tests/test_powerfx_*.py`, `tests/test_finishing_*.py` | testes |

`powerfx/saida/` entra no `.gitignore` (é gerado).

---

### Task 1: Núcleo do gerador e instalador

**Files:**
- Create: `powerfx/__init__.py`, `powerfx/hmlua.py` (cópia), `powerfx/registro.py`, `powerfx/comp.py`, `powerfx/instalar.py`
- Modify: `.gitignore`
- Test: `tests/test_powerfx_core.py`

**Interfaces:**
- Produces: `registro.TRANSICOES/EFEITOS/TITULOS: dict[str, Callable[[], str]]`; decoradores `registro.transicao(nome)`, `registro.efeito(nome)`, `registro.titulo(nome)`; `registro.COR: dict[str, tuple[float,float,float]]`; `registro.p_transicao() -> str` (expressão do progresso 0..1); `comp.efeito_para_comp(texto_setting: str, nome_macro: str) -> str`; `instalar.gerar(saida: str) -> list[tuple[str,str,str]]` (pasta, nome, caminho); `instalar.instalar(saida: str, destino: str) -> None`; constante `instalar.RESOLVE_EDIT`.

- [ ] **Step 1: Copiar o serializador**

```bash
cd ~/Claude/projetos/power-cut
mkdir -p powerfx
cp "$HOME/Claude/arquivo/projetos-2026-12-06/edit davinci/presets/gerador/hmlua.py" powerfx/hmlua.py
touch powerfx/__init__.py
printf 'powerfx/saida/\n' >> .gitignore
```

- [ ] **Step 2: Escrever o teste que falha**

`tests/test_powerfx_core.py`:

```python
import os

from powerfx import registro
from powerfx.comp import efeito_para_comp
from powerfx.hmlua import O, I, IS, tool, macro


def _macro_simples():
    t = O()
    t["Xf"] = tool("Transform", {"Size": I(1.2)}, (0, 0))
    return macro("PFX_Teste", t, [], "Xf", main_input=("Xf", "Input"))


def test_registro_decoradores():
    @registro.efeito("PFX Teste Interno")
    def _f():
        return "x"
    assert registro.EFEITOS["PFX Teste Interno"]() == "x"
    del registro.EFEITOS["PFX Teste Interno"]


def test_progresso_da_transicao_e_clamp():
    p = registro.p_transicao()
    assert "comp.RenderEnd" in p and p.startswith("min(max(")


def test_comp_liga_mediain_e_mediaout():
    texto = efeito_para_comp(_macro_simples(), "PFX_Teste")
    assert "MediaIn1 = MediaIn" in texto
    assert 'MediaOut1 = MediaOut' in texto
    assert 'SourceOp = "MediaIn1"' in texto
    assert 'SourceOp = "PFX_Teste"' in texto
    assert texto.count("{") == texto.count("}")


def test_gerar_e_instalar_em_pasta_temporaria(tmp_path):
    from powerfx import instalar
    feitos = instalar.gerar(str(tmp_path / "saida"))
    assert feitos, "nenhum item gerado"
    for pasta, nome, caminho in feitos:
        assert pasta in ("Transitions", "Effects", "Titles", "Comps")
        assert nome.startswith("PFX ")
        texto = open(caminho, encoding="utf-8").read()
        assert texto.count("{") == texto.count("}"), caminho
    destino = tmp_path / "Edit"
    instalar.instalar(str(tmp_path / "saida"), str(destino))
    for pasta in ("Transitions", "Effects", "Titles"):
        if any(p == pasta for p, _, _ in feitos):
            assert os.listdir(destino / pasta / "POWER FX")
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `HYPECUT_SKIP_GUI_TESTS=1 python3 -m pytest tests/test_powerfx_core.py -q`
Expected: FAIL (`ModuleNotFoundError: powerfx.registro`)

- [ ] **Step 4: Implementar `registro.py`**

```python
"""Registro da biblioteca POWER FX e peças comuns."""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, pub, clamp01, hexrgb  # noqa: F401

TRANSICOES: dict = {}
EFEITOS: dict = {}
TITULOS: dict = {}

COR = {
    "azul": hexrgb("#0643b1"),
    "azul_claro": hexrgb("#5ec6ff"),
    "laranja": hexrgb("#ff8a1f"),
    "branco": (1.0, 1.0, 1.0),
}

W, H = 1920, 1080  # templates usam UseFrameFormatSettings=1, então seguem a timeline


def _registrar(alvo, nome):
    def deco(fn):
        alvo[nome] = fn
        return fn
    return deco


def transicao(nome):
    return _registrar(TRANSICOES, nome)


def efeito(nome):
    return _registrar(EFEITOS, nome)


def titulo(nome):
    return _registrar(TITULOS, nome)


def p_transicao():
    """Progresso 0..1 da transição: numa transição Fusion a comp dura o tempo da transição."""
    return clamp01("time/max(comp.RenderEnd,1)")


def pico(p):
    """0 nas pontas, 1 no meio (seno em graus, como no parser do Fusion)."""
    return f"sin(180*{p})"
```

- [ ] **Step 5: Implementar `comp.py`**

```python
"""Transforma o .setting de um efeito numa composição (.comp) para TimelineItem.ImportFusionComp.

O .setting é `{ Tools = ordered() { NOME = MacroOperator {...} }, ActiveTool = "NOME" }`.
A comp liga MediaIn1 -> NOME -> MediaOut1.
"""


def efeito_para_comp(texto_setting: str, nome_macro: str) -> str:
    corpo = texto_setting.strip()
    assert corpo.startswith("{") and corpo.endswith("}")
    abre = corpo.index("ordered() {") + len("ordered() {")
    fecha = corpo.rindex("ActiveTool")
    ferramentas = corpo[abre:fecha].rstrip().rstrip("}").rstrip().rstrip(",")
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
```

Nota: o `macro()` do `hmlua` declara `MainInput1 = InstanceInput {...}` dentro de `Inputs`; numa comp, a instância da macro recebe `MainInput1 = Input {SourceOp="MediaIn1"}`. O formato exato é confirmado na Task 2 (passo de viabilidade); se o Resolve recusar, a Task 2 troca este arquivo pelo caminho reserva descrito lá.

- [ ] **Step 6: Implementar `instalar.py`**

```python
"""Gera a biblioteca POWER FX e instala no DaVinci.  python3 -m powerfx.instalar [--so-gerar]"""
import os
import re
import shutil
import sys

from powerfx import registro
from powerfx.comp import efeito_para_comp

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "saida")
RESOLVE_EDIT = os.path.expanduser(
    "~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit")
COMPS = os.path.expanduser("~/Library/Application Support/PowerCut/POWER FX/Comps")


def _carregar_modulos():
    # importar registra os itens nos dicionários do registro
    from powerfx import transicoes, efeitos, pop_rabisco  # noqa: F401


def _nome_macro(texto):
    return re.search(r'ActiveTool = "([^"]+)"', texto).group(1)


def gerar(saida: str = SAIDA):
    try:
        _carregar_modulos()
    except ImportError:
        pass  # Task 1: os módulos de itens ainda não existem
    feitos = []
    grupos = (("Transitions", registro.TRANSICOES), ("Effects", registro.EFEITOS), ("Titles", registro.TITULOS))
    for pasta, grupo in grupos:
        for nome, fn in grupo.items():
            texto = fn()
            caminho = os.path.join(saida, pasta, nome + ".setting")
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            feitos.append((pasta, nome, caminho))
            if pasta == "Effects":
                comp = os.path.join(saida, "Comps", nome + ".comp")
                os.makedirs(os.path.dirname(comp), exist_ok=True)
                with open(comp, "w", encoding="utf-8") as f:
                    f.write(efeito_para_comp(texto, _nome_macro(texto)))
                feitos.append(("Comps", nome, comp))
    if not feitos:  # Task 1 sem itens ainda: um item de teste para provar o caminho
        from powerfx.hmlua import O, I, tool, macro
        t = O()
        t["Xf"] = tool("Transform", {"Size": I(1.0)}, (0, 0))
        texto = macro("PFX_Vazio", t, [], "Xf", main_input=("Xf", "Input"))
        caminho = os.path.join(saida, "Effects", "PFX Vazio.setting")
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        open(caminho, "w", encoding="utf-8").write(texto)
        feitos.append(("Effects", "PFX Vazio", caminho))
    return feitos


def instalar(saida: str = SAIDA, destino: str = RESOLVE_EDIT, comps: str = COMPS):
    for pasta in ("Transitions", "Effects", "Titles"):
        origem = os.path.join(saida, pasta)
        if not os.path.isdir(origem):
            continue
        alvo = os.path.join(destino, pasta, "POWER FX")
        if os.path.isdir(alvo):
            shutil.rmtree(alvo)
        shutil.copytree(origem, alvo)
    origem = os.path.join(saida, "Comps")
    if os.path.isdir(origem) and destino == RESOLVE_EDIT:
        if os.path.isdir(comps):
            shutil.rmtree(comps)
        shutil.copytree(origem, comps)


def main():
    feitos = gerar()
    if "--so-gerar" not in sys.argv:
        instalar()
    for pasta, nome, _ in feitos:
        print(f"{pasta:12} {nome}")
    print(len(feitos), "arquivos")


if __name__ == "__main__":
    main()
```

- [ ] **Step 7: Rodar e ver passar**

Run: `HYPECUT_SKIP_GUI_TESTS=1 python3 -m pytest tests/test_powerfx_core.py -q`
Expected: 4 passed

- [ ] **Step 8: Commit**

```bash
git add powerfx tests/test_powerfx_core.py .gitignore
git commit -m "POWER FX: núcleo do gerador, comp e instalador

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Teste de viabilidade no Resolve (projeto de testes)

Objetivo: confirmar os três pontos da spec antes de gerar a biblioteca inteira. Gera uma transição mínima (`PFX Teste Flash`) e um efeito mínimo (`PFX Teste Zoom`), instala, e roda um script no Resolve.

**Files:**
- Create: `scripts/powerfx_viabilidade.py`, `docs/research/powerfx-viabilidade.md` (resultado)

**Interfaces:**
- Produces: resultado escrito em `docs/research/powerfx-viabilidade.md` com, para cada item, "funciona" ou "reserva usada", e o valor exato de `type` aceito por `AddTransition` (ex.: `"PFX Teste Flash"`).

- [ ] **Step 1: Pedir o OK do Higo** para abrir o projeto `POWER FX - Testes` no Resolve (o projeto aberto é salvo e fechado). Não seguir sem o "sim" no chat.

- [ ] **Step 2: Escrever `scripts/powerfx_viabilidade.py`**

```python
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
```

- [ ] **Step 3: Reiniciar o Resolve não é possível por script.** Antes de rodar, pedir ao Higo para fechar e abrir o DaVinci (templates novos só aparecem depois de reabrir). Depois rodar:

```bash
cd ~/Claude/projetos/power-cut
export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
export PYTHONPATH="$RESOLVE_SCRIPT_API/Modules/"
python3 scripts/powerfx_viabilidade.py "<um .MP4 da pasta de mídia da carreata, só leitura>"
```

Expected: `{'transicao_fusion': True, 'importfusioncomp': True, 'ferramentas_comp': [... 'MediaIn1', 'PFX_TesteZoom' ...], 'duplicar': True}`

- [ ] **Step 4: Conferir visualmente** com `get_image` (MCP DaVinci) no meio da transição (quadro `n`) e no meio do clipe 2: precisa haver flash branco e zoom.

- [ ] **Step 5: Registrar o resultado** em `docs/research/powerfx-viabilidade.md`, decidindo:
  - `transicao_fusion` falso → tentar `type` com o caminho `"POWER FX/PFX Teste Flash"`; se ainda falso, **reserva**: transições viram dois efeitos `.comp` (saída no fim do clipe A, entrada no começo do B) e a Task 3 gera cada transição também como par de efeitos. Anotar a decisão.
  - `importfusioncomp` falso ou sem `MediaIn1` ligado → **reserva 1**: `fc = item.AddFusionComp()`, depois `fc.Paste(<tabela>)` lendo o `.setting` com `fusion.GetGlobalPathMap` + `bmd.readfile` dentro do Resolve (testar no `run_script_unsafe`); **reserva 2**: Adjustment Clip na trilha V2 sobre o clipe com o efeito. Anotar qual funcionou e ajustar `powerfx/comp.py`.
- [ ] **Step 6: Commit**

```bash
git add scripts/powerfx_viabilidade.py docs/research/powerfx-viabilidade.md powerfx/comp.py
git commit -m "POWER FX: teste de viabilidade no Resolve e decisão de caminho

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: As 6 transições

**Files:**
- Create: `powerfx/transicoes.py`
- Test: `tests/test_powerfx_transicoes.py`

**Interfaces:**
- Consumes: `registro.transicao`, `registro.p_transicao`, `registro.pico`, `hmlua.*`
- Produces: `registro.TRANSICOES` com as chaves exatas `"PFX Whip Pan"`, `"PFX Zoom Through"`, `"PFX Flash Branco"`, `"PFX Glitch RGB"`, `"PFX Spin"`, `"PFX Slide Blur"`. Constante `transicoes.NOMES: list[str]` (mesma ordem).

- [ ] **Step 1: Teste que falha** (`tests/test_powerfx_transicoes.py`)

```python
from powerfx import registro, transicoes  # noqa: F401

NOMES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]


def test_seis_transicoes_registradas():
    assert transicoes.NOMES == NOMES
    assert set(NOMES) <= set(registro.TRANSICOES)


def test_cada_transicao_tem_duas_entradas_e_progresso():
    for nome in NOMES:
        texto = registro.TRANSICOES[nome]()
        assert "MainInput1 = InstanceInput" in texto, nome
        assert "MainInput2 = InstanceInput" in texto, nome
        assert "comp.RenderEnd" in texto, nome
        assert "GroupOperator" in texto, nome
        assert texto.count("{") == texto.count("}"), nome
```

- [ ] **Step 2: Rodar e ver falhar** — `python3 -m pytest tests/test_powerfx_transicoes.py -q` → FAIL (import)

- [ ] **Step 3: Implementar `powerfx/transicoes.py`**

```python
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
```

- [ ] **Step 4: Rodar e ver passar** — `python3 -m pytest tests/test_powerfx_transicoes.py -q` → 2 passed

- [ ] **Step 5: Instalar e conferir no Resolve** (projeto de testes, depois de o Higo reabrir o DaVinci): `python3 -m powerfx.instalar`; numa timeline de 2 clipes, aplicar cada uma com `AddTransition({"type": <nome>, "category": "fusion", ...})` usando o `type` validado na Task 2 e olhar 3 quadros (25%, 50%, 75%) com `get_image`. Critério: movimento visível, sem quadro preto, sem salto. Ajustar números (só constantes) se algo ficar fraco.

- [ ] **Step 6: Commit**

```bash
git add powerfx/transicoes.py tests/test_powerfx_transicoes.py
git commit -m "POWER FX: 6 transições virais

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Os 6 efeitos de câmera + Card Polaroid

Quatro efeitos vêm do HIGO MOTION (já validados): Zoom Punch, Tremor, Flash Exposição (= HM Flash Superexposição), Push-In Lento (= HM Zoom Lento). Novos: RGB Split, Blur de Velocidade, Card Polaroid.

**Files:**
- Create: `powerfx/efeitos.py`
- Test: `tests/test_powerfx_efeitos.py`

**Interfaces:**
- Consumes: `registro.efeito`, `hmlua.*`
- Produces: `registro.EFEITOS` com `"PFX Zoom Punch"`, `"PFX Tremor"`, `"PFX Flash Exposição"`, `"PFX RGB Split"`, `"PFX Push-In Lento"`, `"PFX Blur de Velocidade"`, `"PFX Card Polaroid"`; `efeitos.CAMERA: list[str]` (os 6 primeiros, nesta ordem). Cada efeito tem os controles publicados `Início (frame)` e `Duração (frames)` (o aplicador não mexe neles; os padrões servem para um efeito no começo do clipe).

- [ ] **Step 1: Teste que falha**

```python
from powerfx import registro, efeitos  # noqa: F401

CAMERA = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Push-In Lento", "PFX Blur de Velocidade"]


def test_efeitos_registrados():
    assert efeitos.CAMERA == CAMERA
    assert set(CAMERA + ["PFX Card Polaroid"]) <= set(registro.EFEITOS)


def test_efeito_tem_uma_entrada_e_controles():
    for nome in CAMERA + ["PFX Card Polaroid"]:
        texto = registro.EFEITOS[nome]()
        assert "MainInput1 = InstanceInput" in texto, nome
        assert "MainInput2" not in texto, nome
        assert "MacroOperator" in texto, nome
        assert texto.count("{") == texto.count("}"), nome
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL (import)

- [ ] **Step 3: Implementar `powerfx/efeitos.py`**

Copiar de `~/Claude/arquivo/projetos-2026-12-06/edit davinci/presets/gerador/efeitos.py` as funções `fx_saida`, `PIVOT`, `zoom_punch`, `tremor`, `flash` (a decorada com `"HM Flash Superexposição"`), `zoom_lento`, trocando: o decorador `@efeito("HM ...")` pelo `@efeito("PFX ...")` do `powerfx.registro`; os nomes de macro `HM_*` por `PFX_*`; e `from base import *` por `from powerfx.hmlua import *` + `from powerfx.registro import efeito, COR`. Depois acrescentar:

```python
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
    t["Foto"] = tool("Transform", {"Size": IE("Saida.Escala"), "Edges": I(0)}, (0, 0))
    t["Moldura"] = tool("RectangleMask", {"Width": IE("Saida.Escala+0.03"), "Height": IE("Saida.Escala*1.777*0.5625+0.05*1.777"),
                                          "Center": I((0.5, 0.485)), "CornerRadius": I(0.02)}, (0, 60))
    t["Branco"] = tool("Background", {"TopLeftRed": I(1), "TopLeftGreen": I(1), "TopLeftBlue": I(1), "TopLeftAlpha": I(1),
                                      "UseFrameFormatSettings": I(1), "EffectMask": IS("Moldura", "Mask")}, (110, 60))
    t["Sombra"] = tool("DropShadow", {"ShadowOffset": I((0.51, 0.49)), "Softness": I(25), "Alpha": I(0.45), "Input": IS("Branco")}, (220, 60))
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
```

Nota: `e_out_back` e `prog` vêm de `powerfx.hmlua`.

- [ ] **Step 4: Rodar e ver passar** — `python3 -m pytest tests/test_powerfx_efeitos.py -q` → 2 passed

- [ ] **Step 5: Conferir no Resolve** (projeto de testes): aplicar cada `.comp` com o caminho validado na Task 2 e olhar os quadros 0, 6 e 20 com `get_image`. Card Polaroid: moldura branca visível com sombra, foto inclinada, entra pelo lado e assenta. Ajustar constantes se preciso.

- [ ] **Step 6: Commit**

```bash
git add powerfx/efeitos.py tests/test_powerfx_efeitos.py
git commit -m "POWER FX: 6 efeitos de câmera e Card Polaroid

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Pacote Pop Rabisco (títulos)

**Files:**
- Create: `powerfx/pop_rabisco.py`
- Test: `tests/test_powerfx_pop_rabisco.py`

**Interfaces:**
- Produces: `registro.TITULOS` com `"PFX Palavra Pop"`, `"PFX Palavra Partida"`, `"PFX Número Destaque"`, `"PFX Faixa Revelação"`, `"PFX Rabisco Brilho"`, `"PFX Rabisco Asterisco"`, `"PFX Rabisco Estrela"`, `"PFX Rabisco Linha Ondulada"`, `"PFX Rabisco Zigue-zague"`, `"PFX Rabisco Explosão"`. Constante `pop_rabisco.NOMES`.

- [ ] **Step 1: Teste que falha**

```python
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
        assert '"StyledText"' in registro.TITULOS[nome]() or "StyledText" in registro.TITULOS[nome](), nome
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL

- [ ] **Step 3: Implementar `powerfx/pop_rabisco.py`**

```python
"""Pop Rabisco: lettering com pop e rabiscos que se desenham (técnica de motion institucional, arte própria)."""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, macro, pub, prog, e_out_back, e_out_cubic, e_in_cubic
from powerfx.registro import titulo, COR

NOMES = ["PFX Palavra Pop", "PFX Palavra Partida", "PFX Número Destaque", "PFX Faixa Revelação",
         "PFX Rabisco Brilho", "PFX Rabisco Asterisco", "PFX Rabisco Estrela",
         "PFX Rabisco Linha Ondulada", "PFX Rabisco Zigue-zague", "PFX Rabisco Explosão"]

FONTE = "Poppins"
PIN = prog(0, "Saida.InDur")
POUT = prog("comp.RenderEnd-Saida.OutDur", "Saida.OutDur")


def _saida(t, src, extra_user=None, extra_inputs=None, in_dur=12, out_dur=8, pos=(600, 0)):
    """Transform final: escala pop na entrada, encolhe e some na saída; guarda os controles."""
    u = O()
    u["InDur"] = uc_number("Entrada (frames)", in_dur, 0, 60, integer=True)
    u["OutDur"] = uc_number("Saída (frames)", out_dur, 0, 60, integer=True)
    if extra_user:
        u.update(extra_user)
    d = {"Input": IS(src), "InDur": I(in_dur), "OutDur": I(out_dur),
         "Size": IE(f"{e_out_back(PIN, 1.7)}*(1-{e_in_cubic(POUT)})")}
    if extra_inputs:
        d.update(extra_inputs)
    t["Saida"] = tool("Transform", d, pos, user=u)


def _texto(nome, texto, estilo, tam, rgb, centro=(0.5, 0.5), pos=(0, 0)):
    return tool("TextPlus", {
        "UseFrameFormatSettings": I(1), "StyledText": I(texto), "Font": I(FONTE), "Style": I(estilo),
        "Size": I(tam), "Red1": I(rgb[0]), "Green1": I(rgb[1]), "Blue1": I(rgb[2]), "Center": I(centro),
    }, pos)


def _pubs_texto(op, padrao):
    return [pub(op, "StyledText", "Texto", padrao), pub(op, "Font", "Fonte"), pub(op, "Style", "Estilo"),
            pub(op, "Size", "Tamanho"), pub(op, "Red1", "Cor", group=1), pub(op, "Green1", "Cor", group=1),
            pub(op, "Blue1", "Cor", group=1)]


def _pubs_saida():
    return [pub("Saida", "Center", "Posição", (0.5, 0.5)), pub("Saida", "InDur", "Entrada (frames)", 12),
            pub("Saida", "OutDur", "Saída (frames)", 8)]


@titulo("PFX Palavra Pop")
def palavra_pop():
    t = O()
    t["Texto"] = _texto("Texto", "Sonhos", "ExtraBold", 0.16, COR["branco"])
    _saida(t, "Texto", pos=(110, 0))
    return macro("PFX_PalavraPop", t, _pubs_texto("Texto", "Sonhos") + _pubs_saida(), "Saida")


@titulo("PFX Palavra Partida")
def palavra_partida():
    """Duas linhas (sílabas) que entram uma depois da outra, a 2ª com atraso."""
    t = O()
    t["L1"] = _texto("L1", "Edu", "ExtraBold", 0.17, COR["branco"], (0.42, 0.56))
    t["L2"] = _texto("L2", "cação", "ExtraBold", 0.17, COR["branco"], (0.55, 0.42), pos=(0, 40))
    atraso = prog("Saida.InDur*0.45", "Saida.InDur")
    t["L2Pop"] = tool("Transform", {"Size": IE(e_out_back(atraso, 1.7)), "Pivot": I((0.55, 0.42)), "Input": IS("L2")}, (110, 40))
    t["Junta"] = tool("Merge", {"Background": IS("L1"), "Foreground": IS("L2Pop"), "PerformDepthMerge": I(0)}, (220, 0))
    _saida(t, "Junta", in_dur=16, pos=(330, 0))
    pubs = [pub("L1", "StyledText", "Linha 1", "Edu"), pub("L2", "StyledText", "Linha 2", "cação"),
            pub("L1", "Font", "Fonte"), pub("L1", "Size", "Tamanho 1"), pub("L2", "Size", "Tamanho 2")] + _pubs_saida()
    return macro("PFX_PalavraPartida", t, pubs, "Saida")


def _rabisco_linha(pontos, largura=0.006, cor=COR["laranja"], pos=(0, 0)):
    """Linha aberta (B-spline) que se desenha: WriteLength 0 -> 1 na entrada."""
    pts = ", ".join(f"{{ X = {x}, Y = {y} }}" for x, y in pontos)
    from powerfx.hmlua import L, T
    return tool("sBSpline", {
        "Solid": I(0), "BorderWidth": I(largura), "CapStyle": I(1),
        "WriteLength": IE(e_out_cubic(PIN)),
        "Red": I(cor[0]), "Green": I(cor[1]), "Blue": I(cor[2]),
        "Polyline": T("Input", {"Value": L("BSplinePolyline { Closed = false, Points = { " + pts + " } }")}),
    }, pos)


@titulo("PFX Número Destaque")
def numero_destaque():
    t = O()
    t["Num"] = _texto("Num", "2027", "Black", 0.3, COR["laranja"], (0.5, 0.55))
    t["Sub"] = _texto("Sub", "Matrículas", "Bold", 0.06, COR["branco"], (0.5, 0.75), pos=(0, 40))
    t["Risco1"] = _rabisco_linha([(-0.18, 0), (-0.06, 0.012), (0.06, -0.01), (0.18, 0.006)], pos=(0, 80))
    t["Risco2"] = _rabisco_linha([(-0.14, -0.03), (0, -0.018), (0.14, -0.035)], pos=(0, 120))
    t["RiscosM"] = tool("sMerge", {"Input1": IS("Risco1"), "Input2": IS("Risco2")}, (110, 100))
    t["RiscosXf"] = tool("sTransform", {"Translate.Y": I(-0.17)}, (220, 100))
    t["RiscosXf"].body["Inputs"]["Input"] = IS("RiscosM")
    t["Riscos"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("RiscosXf")}, (330, 100))
    t["J1"] = tool("Merge", {"Background": IS("Riscos"), "Foreground": IS("Num"), "PerformDepthMerge": I(0)}, (440, 0))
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
    t["Faixa"] = tool("sRectangle", {"Width": IE(f"1.2*{varre}"), "Height": I(0.16), "Translate.X": IE(f"-0.6+0.6*{varre}"),
                                     "Red": I(COR["azul"][0]), "Green": I(COR["azul"][1]), "Blue": I(COR["azul"][2])}, (0, 0))
    t["FaixaR"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Faixa")}, (110, 0))
    t["Texto"] = _texto("Texto", "Uma história", "ExtraBold", 0.1, COR["branco"], pos=(0, 40))
    t["TextoFade"] = tool("BrightnessContrast", {"Alpha": I(1), "Gain": IE(e_out_cubic(prog("Saida.InDur*0.4", "Saida.InDur*0.6"))),
                                                 "Input": IS("Texto")}, (110, 40))
    t["Junta"] = tool("Merge", {"Background": IS("FaixaR"), "Foreground": IS("TextoFade"), "PerformDepthMerge": I(0)}, (220, 0))
    t["Saida"] = tool("Transform", {"Input": IS("Junta"), "InDur": I(16), "OutDur": I(8)}, (330, 0),
                      user=O({"InDur": uc_number("Entrada (frames)", 16, 0, 60, integer=True),
                              "OutDur": uc_number("Saída (frames)", 8, 0, 60, integer=True)}))
    pubs = _pubs_texto("Texto", "Uma história") + [pub("Faixa", "Red", "Cor da faixa", group=2),
                                                   pub("Faixa", "Green", "Cor da faixa", group=2),
                                                   pub("Faixa", "Blue", "Cor da faixa", group=2)] + _pubs_saida()
    return macro("PFX_FaixaRevelacao", t, pubs, "Saida")


def _rabisco_forma(nome_macro, forma, cor):
    """Forma que se desenha (contorno) e depois gira levemente; sRender + saída pop."""
    t = O()
    t["Forma"] = forma
    t["Contorno"] = tool("sOutline", {"Thickness": I(0.008), "WriteLength": IE(e_out_cubic(PIN)), "Input": IS("Forma")}, (110, 0))
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Contorno")}, (220, 0))
    _saida(t, "Render", extra_inputs={"Angle": IE("8*sin(time*6)")}, pos=(330, 0))
    pubs = [pub("Forma", "Red", "Cor", cor[0], group=1), pub("Forma", "Green", "Cor", cor[1], group=1),
            pub("Forma", "Blue", "Cor", cor[2], group=1), pub("Contorno", "Thickness", "Espessura", 0.008),
            pub("Saida", "Size", "Tamanho geral", 1)] + _pubs_saida()
    return macro(nome_macro, t, pubs, "Saida")


def _estrela(pontas, profundidade, tam, cor):
    return tool("sStar", {"Points": I(pontas), "Depth": I(profundidade), "Width": I(tam), "Height": I(tam),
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


def _rabisco_aberto(nome_macro, pontos, cor):
    t = O()
    t["Forma"] = _rabisco_linha(pontos, 0.007, cor)
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Forma")}, (110, 0))
    _saida(t, "Render", pos=(220, 0))
    pubs = [pub("Forma", "Red", "Cor", cor[0], group=1), pub("Forma", "Green", "Cor", cor[1], group=1),
            pub("Forma", "Blue", "Cor", cor[2], group=1), pub("Forma", "BorderWidth", "Espessura", 0.007),
            pub("Saida", "Size", "Tamanho geral", 1)] + _pubs_saida()
    return macro(nome_macro, t, pubs, "Saida")


@titulo("PFX Rabisco Linha Ondulada")
def rabisco_ondulada():
    pts = [(-0.2 + i * 0.05, 0.02 * (1 if i % 2 else -1)) for i in range(9)]
    return _rabisco_aberto("PFX_RabiscoOndulada", pts, COR["laranja"])


@titulo("PFX Rabisco Zigue-zague")
def rabisco_zigue():
    pts = [(-0.15 + i * 0.05, 0.03 * (1 if i % 2 else -1)) for i in range(7)]
    return _rabisco_aberto("PFX_RabiscoZigue", pts, COR["azul_claro"])


@titulo("PFX Rabisco Explosão")
def rabisco_explosao():
    """Traços curtos saindo do centro (sDuplicate de um traço girado)."""
    t = O()
    t["Traco"] = _rabisco_linha([(0.05, 0), (0.1, 0)], 0.008, COR["laranja"])
    t["Copias"] = tool("sDuplicate", {"Copies": I(8), "XRotation": I(45), "Input": IS("Traco")}, (110, 0))
    t["Render"] = tool("sRender", {"UseFrameFormatSettings": I(1), "Input": IS("Copias")}, (220, 0))
    _saida(t, "Render", pos=(330, 0))
    pubs = [pub("Traco", "Red", "Cor", COR["laranja"][0], group=1), pub("Traco", "Green", "Cor", COR["laranja"][1], group=1),
            pub("Traco", "Blue", "Cor", COR["laranja"][2], group=1), pub("Saida", "Size", "Tamanho geral", 1)] + _pubs_saida()
    return macro("PFX_RabiscoExplosao", t, pubs, "Saida")
```

Notas para quem implementar:
- A linha `t["RiscosXf"].body["Inputs"]["Input"] = IS("RiscosM")` liga a entrada do `sTransform` (o `tool()` não recebe `Input` no mesmo dicionário quando já há chaves com ponto). Se ficar estranho, passe `"Input": IS("RiscosM")` direto no dicionário do `tool(...)` e apague a linha.
- O nome do controle de rotação no `sDuplicate` está no `FusionToolReference.md` (`get_docs`, seção "sDuplicate"); se não for `XRotation`, use o ID que a seção mostrar.

- [ ] **Step 4: Rodar e ver passar** — `python3 -m pytest tests/test_powerfx_pop_rabisco.py -q` → 2 passed

- [ ] **Step 5: Conferir no Resolve** (projeto de testes): inserir cada título com `timeline.InsertFusionTitleIntoTimeline("<nome>")` numa trilha acima e olhar os quadros 3, 12 e 30 com `get_image`. Critérios: acentos certos ("ç", "ã"), rabisco desenhando (meio do traço no quadro 3), pop com leve sobressalto, nada cortado nas bordas em 1080x1920 e 1920x1080.

- [ ] **Step 6: Instalar tudo e commit**

```bash
python3 -m powerfx.instalar
git add powerfx/pop_rabisco.py tests/test_powerfx_pop_rabisco.py
git commit -m "POWER FX: pacote Pop Rabisco (lettering e rabiscos animados)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Planejador

**Files:**
- Create: `hypecut/finishing/__init__.py`, `hypecut/finishing/planner.py`
- Test: `tests/test_finishing_planner.py`

**Interfaces:**
- Produces:

```python
@dataclass
class Clip:            # um item da trilha V1, em quadros da timeline
    index: int
    start: int
    end: int
    energy: float = 0.5   # 0..1

@dataclass
class Action:
    kind: str           # "transition" | "effect"
    clip_index: int     # transição: entre clip_index e clip_index+1; efeito: no clip_index
    name: str           # nome POWER FX, ex. "PFX Whip Pan"
    duration: int = 0   # quadros (só transição)

def plan(clips: list[Clip], fps: float, intensity: str = "viral", beats: list[int] | None = None,
         seed: int = 0) -> list[Action]
```

`intensity` ∈ `{"sutil", "viral", "insano"}`; `beats` em quadros da timeline.

- [ ] **Step 1: Teste que falha**

```python
from hypecut.finishing.planner import Clip, plan

FPS = 24.0


def _clips(n, dur=48, energia=0.5):
    return [Clip(i, i * dur, (i + 1) * dur, energia) for i in range(n)]


def _trans(acoes):
    return [a for a in acoes if a.kind == "transition"]


def test_proporcao_por_intensidade():
    clips = _clips(61)
    cortes = 60
    sutil = len(_trans(plan(clips, FPS, "sutil", seed=1)))
    viral = len(_trans(plan(clips, FPS, "viral", seed=1)))
    insano = len(_trans(plan(clips, FPS, "insano", seed=1)))
    assert 5 <= sutil <= 15
    assert 14 <= viral <= 26
    assert 32 <= insano <= 48
    assert sutil < viral < insano < cortes


def test_nunca_repete_transicao_seguida():
    nomes = [a.name for a in _trans(plan(_clips(80), FPS, "insano", seed=3))]
    assert all(a != b for a, b in zip(nomes, nomes[1:]))


def test_clipe_curto_nao_recebe_transicao():
    clips = _clips(10)
    clips[4] = Clip(4, clips[4].start, clips[4].start + 10, 0.5)  # 10 quadros < 0,5 s
    for a in _trans(plan(clips, FPS, "insano", seed=2)):
        assert a.clip_index not in (3, 4)


def test_duracao_limitada_a_40_por_cento_do_menor():
    clips = [Clip(0, 0, 20, 0.5), Clip(1, 20, 200, 0.5)]
    for a in _trans(plan(clips, FPS, "insano", seed=0)):
        assert a.duration <= 8


def test_batida_tem_prioridade():
    clips = _clips(31)
    batidas = [c.end for c in clips[:30:3]]  # 10 cortes na batida
    trans = _trans(plan(clips, FPS, "viral", beats=batidas, seed=5))
    na_batida = sum(1 for a in trans if clips[a.clip_index].end in batidas)
    assert na_batida >= 8


def test_mesma_semente_mesmo_plano_outra_semente_muda():
    clips = _clips(40)
    assert plan(clips, FPS, "viral", seed=7) == plan(clips, FPS, "viral", seed=7)
    assert plan(clips, FPS, "viral", seed=7) != plan(clips, FPS, "viral", seed=8)


def test_push_in_so_em_calmo_e_longo():
    clips = [Clip(0, 0, 24, 0.2), Clip(1, 24, 24 + 96, 0.2), Clip(2, 120, 168, 0.9)]
    efeitos = [a for a in plan(clips, FPS, "viral", seed=0) if a.kind == "effect"]
    for a in efeitos:
        if a.name == "PFX Push-In Lento":
            assert a.clip_index == 1


def test_sutil_sem_impacto_em_vizinhos():
    clips = _clips(40, energia=0.95)
    impacto = {"PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Blur de Velocidade"}
    idx = sorted(a.clip_index for a in plan(clips, FPS, "sutil", seed=4) if a.kind == "effect" and a.name in impacto)
    assert all(b - a > 1 for a, b in zip(idx, idx[1:]))
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL (import)

- [ ] **Step 3: Implementar `hypecut/finishing/planner.py`**

```python
"""Planejador do Acabamento: decide onde entram transições e efeitos POWER FX. Não toca no Resolve."""
from __future__ import annotations

import random
from dataclasses import dataclass

TRANSICOES = ["PFX Whip Pan", "PFX Zoom Through", "PFX Flash Branco", "PFX Glitch RGB", "PFX Spin", "PFX Slide Blur"]
IMPACTO = ["PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Blur de Velocidade"]
CALMO = "PFX Push-In Lento"

TAXA_TRANSICAO = {"sutil": 1 / 6, "viral": 1 / 3, "insano": 2 / 3}
LIMIAR_IMPACTO = {"sutil": 0.85, "viral": 0.65, "insano": 0.45}
DURACAO_PADRAO_S = 0.4
TOLERANCIA_BATIDA = 2  # quadros


@dataclass
class Clip:
    index: int
    start: int
    end: int
    energy: float = 0.5

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass
class Action:
    kind: str
    clip_index: int
    name: str
    duration: int = 0


def _na_batida(quadro: int, beats: list[int]) -> bool:
    return any(abs(quadro - b) <= TOLERANCIA_BATIDA for b in beats)


def plan(clips, fps, intensity="viral", beats=None, seed=0):
    if intensity not in TAXA_TRANSICAO:
        raise ValueError(f"intensidade desconhecida: {intensity}")
    rng = random.Random(seed)
    beats = beats or []
    minimo = int(round(0.5 * fps))
    acoes: list[Action] = []

    # ── transições ─────────────────────────────────────────────
    candidatos = []
    for a, b in zip(clips, clips[1:]):
        if a.length < minimo or b.length < minimo:
            continue
        prioridade = (1 if _na_batida(a.end, beats) else 0, rng.random())
        candidatos.append((prioridade, a, b))
    total_cortes = max(len(clips) - 1, 0)
    alvo = round(total_cortes * TAXA_TRANSICAO[intensity])
    escolhidos = sorted(candidatos, key=lambda c: c[0], reverse=True)[:alvo]
    escolhidos.sort(key=lambda c: c[1].index)
    ultimo = None
    for _, a, b in escolhidos:
        opcoes = [n for n in TRANSICOES if n != ultimo]
        nome = rng.choice(opcoes)
        dur = min(int(round(DURACAO_PADRAO_S * fps)), int(0.4 * min(a.length, b.length)))
        acoes.append(Action("transition", a.index, nome, dur))
        ultimo = nome

    # ── efeitos de câmera ──────────────────────────────────────
    ultimo_impacto = -10
    ultimo_efeito = None
    for c in clips:
        comeca_na_batida = _na_batida(c.start, beats)
        energia = c.energy + (0.15 if comeca_na_batida else 0.0)
        if energia >= LIMIAR_IMPACTO[intensity] and c.length >= minimo:
            if intensity == "sutil" and c.index - ultimo_impacto <= 1:
                continue
            nome = rng.choice([n for n in IMPACTO if n != ultimo_efeito])
            acoes.append(Action("effect", c.index, nome))
            ultimo_impacto, ultimo_efeito = c.index, nome
        elif c.energy < 0.35 and c.length > 3 * fps and rng.random() < 0.6:
            acoes.append(Action("effect", c.index, CALMO))
    return acoes
```

- [ ] **Step 4: Rodar e ver passar** — `python3 -m pytest tests/test_finishing_planner.py -q` → 8 passed. Se `test_proporcao_por_intensidade` falhar por pouco, ajuste só o arredondamento de `alvo`, não o teste.

- [ ] **Step 5: Commit**

```bash
git add hypecut/finishing tests/test_finishing_planner.py
git commit -m "Acabamento: planejador de transições e efeitos

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Energia por clipe

**Files:**
- Create: `hypecut/finishing/energy.py`
- Test: `tests/test_finishing_energy.py`

**Interfaces:**
- Consumes: nada do Resolve; recebe caminhos e tempos.
- Produces: `clip_energy(file_path: str, start_sec: float, end_sec: float, samples: int = 3) -> float` (0..1); `normalize(values: list[float]) -> list[float]` (0..1 pelo percentil 10–90).

- [ ] **Step 1: Teste que falha**

```python
import numpy as np
import cv2

from hypecut.finishing.energy import clip_energy, normalize


def _video(path, movendo):
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (160, 90))
    for i in range(48):
        f = np.zeros((90, 160, 3), np.uint8)
        x = (i * 6) % 140 if movendo else 40
        f[30:60, x:x + 20] = 255
        out.write(f)
    out.release()


def test_movimento_tem_mais_energia(tmp_path):
    parado, mexendo = tmp_path / "p.mp4", tmp_path / "m.mp4"
    _video(parado, False)
    _video(mexendo, True)
    assert clip_energy(str(mexendo), 0, 2) > clip_energy(str(parado), 0, 2)


def test_arquivo_invalido_da_meio_termo():
    assert clip_energy("/nao/existe.mp4", 0, 1) == 0.5


def test_normalize():
    assert normalize([]) == []
    r = normalize([0.0, 1.0, 2.0, 3.0, 100.0])
    assert min(r) == 0.0 and max(r) == 1.0
    assert normalize([5.0, 5.0]) == [0.5, 0.5]
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL

- [ ] **Step 3: Implementar**

```python
"""Energia de um trecho: diferença média entre quadros amostrados (rápido, sem IA)."""
from __future__ import annotations

import cv2
import numpy as np


def clip_energy(file_path, start_sec, end_sec, samples=3):
    cap = cv2.VideoCapture(file_path)
    if not cap.isOpened():
        return 0.5
    try:
        dur = max(end_sec - start_sec, 0.04)
        quadros = []
        for k in range(samples + 1):
            cap.set(cv2.CAP_PROP_POS_MSEC, (start_sec + dur * k / samples * 0.98) * 1000)
            ok, f = cap.read()
            if not ok:
                continue
            quadros.append(cv2.cvtColor(cv2.resize(f, (160, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32))
        if len(quadros) < 2:
            return 0.5
        difs = [float(np.mean(np.abs(a - b))) / 255.0 for a, b in zip(quadros, quadros[1:])]
        return float(min(1.0, np.mean(difs) * 6))
    finally:
        cap.release()


def normalize(values):
    if not values:
        return []
    lo, hi = np.percentile(values, 10), np.percentile(values, 90)
    if hi - lo < 1e-9:
        return [0.5 for _ in values]
    return [float(min(1.0, max(0.0, (v - lo) / (hi - lo)))) for v in values]
```

- [ ] **Step 4: Rodar e ver passar** → 3 passed

- [ ] **Step 5: Commit**

```bash
git add hypecut/finishing/energy.py tests/test_finishing_energy.py
git commit -m "Acabamento: energia por clipe

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: Aplicador no Resolve

**Files:**
- Create: `hypecut/finishing/applier.py`
- Test: `tests/test_finishing_applier.py` (com objetos falsos do Resolve)

**Interfaces:**
- Consumes: `planner.Clip`, `planner.Action`, `planner.plan`, `energy.clip_energy`, `energy.normalize`, `powerfx.instalar.COMPS`.
- Produces:

```python
def read_clips(timeline) -> tuple[list[Clip], list[object]]       # Clips da V1 + os TimelineItems na mesma ordem
def duplicate(timeline, suffix: str = " · Acabamento") -> object    # nova timeline (cópia)
def apply(timeline_copy, actions: list[Action], comps_dir: str) -> dict
# resumo: {"transitions": int, "effects": int, "fallbacks": int, "failed": list[str], "by_name": dict[str,int]}
NATIVE_FALLBACK: dict[str, str]  # PFX -> transição nativa equivalente
```

- [ ] **Step 1: Teste que falha**

```python
from hypecut.finishing import applier
from hypecut.finishing.planner import Action


class Item:
    def __init__(self, start, end, aceita_fusion=True, aceita_comp=True):
        self.start, self.end = start, end
        self.aceita_fusion, self.aceita_comp = aceita_fusion, aceita_comp
        self.transicoes, self.comps = [], []

    def GetStart(self):
        return self.start

    def GetEnd(self):
        return self.end

    def GetType(self):
        return "video"

    def GetMediaPoolItem(self):
        return None

    def AddTransition(self, opts):
        if opts["category"] == "fusion" and not self.aceita_fusion:
            return None
        self.transicoes.append(opts)
        return object()

    def ImportFusionComp(self, path):
        if not self.aceita_comp:
            return None
        self.comps.append(path)
        return object()


class Timeline:
    def __init__(self, itens):
        self.itens = itens

    def GetItemListInTrack(self, kind, idx):
        return self.itens if (kind, idx) == ("video", 1) else []

    def GetStartFrame(self):
        return 0

    def GetName(self):
        return "carreata"

    def DuplicateTimeline(self, nome):
        self.copia = nome
        return Timeline(self.itens)


def test_read_clips_em_quadros_relativos():
    tl = Timeline([Item(0, 48), Item(48, 120)])
    clips, itens = applier.read_clips(tl)
    assert [(c.start, c.end) for c in clips] == [(0, 48), (48, 120)]
    assert len(itens) == 2


def test_duplicate_usa_sufixo():
    tl = Timeline([Item(0, 10)])
    applier.duplicate(tl)
    assert tl.copia == "carreata · Acabamento"


def test_apply_conta_e_usa_reserva(tmp_path):
    a, b, c = Item(0, 48, aceita_fusion=False), Item(48, 96), Item(96, 144, aceita_comp=False)
    tl = Timeline([a, b, c])
    acoes = [Action("transition", 0, "PFX Whip Pan", 10), Action("transition", 1, "PFX Flash Branco", 10),
             Action("effect", 1, "PFX Zoom Punch"), Action("effect", 2, "PFX Tremor")]
    (tmp_path / "PFX Zoom Punch.comp").write_text("x")
    (tmp_path / "PFX Tremor.comp").write_text("x")
    r = applier.apply(tl, acoes, str(tmp_path))
    assert r["transitions"] == 2 and r["fallbacks"] == 1
    assert a.transicoes[0]["category"] == "simple"
    assert r["effects"] == 1 and r["failed"] == ["PFX Tremor (clipe 3)"]
    assert r["by_name"]["PFX Zoom Punch"] == 1
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL

- [ ] **Step 3: Implementar**

```python
"""Aplica o plano do Acabamento numa cópia da timeline (API do Resolve 21.2.1)."""
from __future__ import annotations

import os
from collections import Counter

from hypecut.finishing.planner import Action, Clip

NATIVE_FALLBACK = {
    "PFX Whip Pan": "Blur Dissolve",
    "PFX Zoom Through": "Cross Dissolve",
    "PFX Flash Branco": "Dip To Color Dissolve",
    "PFX Glitch RGB": "Cross Dissolve",
    "PFX Spin": "Blur Dissolve",
    "PFX Slide Blur": "Push",
}


def read_clips(timeline):
    base = timeline.GetStartFrame()
    itens = [i for i in (timeline.GetItemListInTrack("video", 1) or []) if i.GetType() != "transition"]
    clips = [Clip(k, int(i.GetStart() - base), int(i.GetEnd() - base)) for k, i in enumerate(itens)]
    return clips, itens


def duplicate(timeline, suffix=" · Acabamento"):
    copia = timeline.DuplicateTimeline(timeline.GetName() + suffix)
    if copia is None:
        raise RuntimeError("O DaVinci não conseguiu duplicar a timeline")
    return copia


def _transicao(item, acao):
    opts = {"type": acao.name, "category": "fusion", "position": "end", "alignment": "center",
            "duration": max(acao.duration, 2)}
    if item.AddTransition(opts) is not None:
        return "ok"
    nativa = dict(opts, type=NATIVE_FALLBACK.get(acao.name, "Cross Dissolve"), category="simple")
    return "reserva" if item.AddTransition(nativa) is not None else "falhou"


def apply(timeline_copy, actions, comps_dir):
    _, itens = read_clips(timeline_copy)
    r = {"transitions": 0, "effects": 0, "fallbacks": 0, "failed": [], "by_name": Counter()}
    for acao in actions:
        if acao.clip_index >= len(itens):
            continue
        item = itens[acao.clip_index]
        rotulo = f"{acao.name} (clipe {acao.clip_index + 1})"
        try:
            if acao.kind == "transition":
                res = _transicao(item, acao)
                if res == "falhou":
                    r["failed"].append(rotulo)
                    continue
                r["transitions"] += 1
                r["fallbacks"] += res == "reserva"
            else:
                caminho = os.path.join(comps_dir, acao.name + ".comp")
                if not os.path.isfile(caminho) or item.ImportFusionComp(caminho) is None:
                    r["failed"].append(rotulo)
                    continue
                r["effects"] += 1
            r["by_name"][acao.name] += 1
        except Exception:
            r["failed"].append(rotulo)
    r["by_name"] = dict(r["by_name"])
    return r
```

Se a Task 2 escolheu uma reserva para efeitos (Paste ou Adjustment Clip), trocar só o ramo `else` de `apply` pela chamada decidida lá, mantendo o mesmo resumo.

- [ ] **Step 4: Rodar e ver passar** → 3 passed

- [ ] **Step 5: Commit**

```bash
git add hypecut/finishing/applier.py tests/test_finishing_applier.py
git commit -m "Acabamento: aplicador com reserva nativa

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Ponte (`bridge.py`)

**Files:**
- Modify: `bridge.py` (novos handlers antes de `def main()`; registro no dicionário `METHODS`)
- Test: `tests/test_finishing_bridge.py`

**Interfaces:**
- Consumes: `applier.read_clips/duplicate/apply`, `planner.plan`, `energy.clip_energy/normalize`, `powerfx.instalar.gerar/instalar/COMPS`, `hypecut.beat_detection.detect_beats` (já existe; conferir assinatura em `hypecut/beat_detection.py` antes de usar).
- Produces (JSON-RPC por stdin/stdout, mesmo formato dos outros métodos):
  - `finishing_plan` params `{intensity, music_path?, seed}` → `{"timeline": str, "clips": int, "transitions": int, "effects": int, "by_name": {...}}`
  - `finishing_apply` params iguais → `{"timeline": str, "copy": str, "seed": int, ...resumo do applier}`
  - progresso: `_progress(req_id, "finishing", frac, status)`

- [ ] **Step 1: Teste que falha** (função pura que monta os clipes com energia, testável sem Resolve)

```python
import bridge


def test_resumo_do_plano():
    from hypecut.finishing.planner import Action
    acoes = [Action("transition", 0, "PFX Spin", 8), Action("effect", 1, "PFX Tremor"), Action("effect", 2, "PFX Tremor")]
    r = bridge._resumo_plano(acoes)
    assert r == {"transitions": 1, "effects": 2, "by_name": {"PFX Spin": 1, "PFX Tremor": 2}}
```

- [ ] **Step 2: Rodar e ver falhar** → FAIL (`_resumo_plano` não existe)

- [ ] **Step 3: Implementar em `bridge.py`**

```python
def _resumo_plano(acoes):
    from collections import Counter
    return {
        "transitions": sum(a.kind == "transition" for a in acoes),
        "effects": sum(a.kind == "effect" for a in acoes),
        "by_name": dict(Counter(a.name for a in acoes)),
    }


def _montar_plano(req_id, params, timeline):
    from hypecut.finishing import applier, planner, energy
    fps = float(timeline.GetSetting("timelineFrameRate") or 24)
    clips, itens = applier.read_clips(timeline)
    brutas = []
    for k, (c, item) in enumerate(zip(clips, itens), start=1):
        _progress(req_id, "finishing", 0.6 * k / max(len(clips), 1), f"Medindo energia {k}/{len(clips)}")
        mpi = item.GetMediaPoolItem()
        caminho = mpi.GetClipProperty().get("File Path", "") if mpi else ""
        ini = item.GetLeftOffset() / fps if hasattr(item, "GetLeftOffset") else 0.0
        brutas.append(energy.clip_energy(caminho, ini, ini + c.length / fps) if caminho else 0.5)
    for c, e in zip(clips, energy.normalize(brutas)):
        c.energy = e
    beats = []
    if params.get("music_path"):
        from hypecut.beat_detection import detect_beats
        info = detect_beats(params["music_path"])
        tempos = info.get("beat_times", []) if isinstance(info, dict) else list(info)
        beats = [int(round(t * fps)) for t in tempos]
    acoes = planner.plan(clips, fps, params.get("intensity", "viral"), beats, int(params.get("seed", 0)))
    return clips, acoes


def _timeline_atual():
    from hypecut import resolve_connector as rc
    proj = rc.get_current_project(rc.get_resolve_app())
    tl = proj.GetCurrentTimeline()
    if tl is None:
        raise RuntimeError("Nenhuma timeline aberta no DaVinci")
    return proj, tl


def _handle_finishing_plan(req_id, params):
    try:
        _, tl = _timeline_atual()
        clips, acoes = _montar_plano(req_id, params, tl)
        _respond(req_id, result={"timeline": tl.GetName(), "clips": len(clips), **_resumo_plano(acoes)})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})


def _handle_finishing_apply(req_id, params):
    from hypecut.finishing import applier
    from powerfx import instalar
    try:
        proj, tl = _timeline_atual()
        if not os.path.isdir(instalar.COMPS):
            _progress(req_id, "finishing", 0.05, "Instalando a biblioteca POWER FX...")
            instalar.instalar(instalar.SAIDA if instalar.gerar() else instalar.SAIDA)
        clips, acoes = _montar_plano(req_id, params, tl)
        _progress(req_id, "finishing", 0.7, "Criando a cópia da timeline...")
        copia = applier.duplicate(tl)
        proj.SetCurrentTimeline(copia)
        _progress(req_id, "finishing", 0.8, "Aplicando transições e efeitos...")
        resumo = applier.apply(copia, acoes, instalar.COMPS)
        _progress(req_id, "finishing", 1.0, "Acabamento pronto")
        _respond(req_id, result={"timeline": tl.GetName(), "copy": copia.GetName(),
                                 "seed": int(params.get("seed", 0)), **resumo})
    except Exception as exc:
        _respond(req_id, error={"code": -1, "message": str(exc)})
```

E registrar no dicionário `METHODS` (procure `METHODS = {` em `bridge.py`):

```python
    "finishing_plan": _handle_finishing_plan,
    "finishing_apply": _handle_finishing_apply,
```

Conferir se `os` já é importado no topo de `bridge.py` (é usado em `_run_analysis`); se não, importar. O source offset do item: usar `item.GetLeftOffset()` (API 21) para saber onde o trecho começa no arquivo; se não existir na versão, cai em 0.

- [ ] **Step 4: Rodar e ver passar** — `python3 -m pytest tests/test_finishing_bridge.py -q` → 1 passed; e a suíte toda.

- [ ] **Step 5: Teste real de leitura (sem aplicar)** no projeto de testes:

```bash
printf '%s\n' '{"id":1,"method":"finishing_plan","params":{"intensity":"viral","seed":1}}' | python3 bridge.py
```
Expected: `{"id": 1, "result": {"timeline": "...", "clips": N, "transitions": ..., ...}}`

- [ ] **Step 6: Commit**

```bash
git add bridge.py tests/test_finishing_bridge.py
git commit -m "Acabamento: métodos na ponte (plano e aplicar)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: Aba Acabamento na interface

**Files:**
- Modify: `preload.js` (expor `finishingPlan`, `finishingApply`), `main.js` (handlers IPC), `renderer/index.html` (nova aba e tela), `renderer/styles/screens.css`
- Create: `renderer/scripts/finishing.js`

**Interfaces:**
- Consumes: métodos da ponte `finishing_plan` e `finishing_apply`.
- Produces: `window.powercut.finishingPlan(params)` e `window.powercut.finishingApply(params)` (Promises).

- [ ] **Step 1: Ler como as abas e o IPC estão feitos hoje**: `grep -n "ipcMain.handle\|bridge:" main.js`, `cat preload.js`, `grep -n "tab\|screen-" renderer/index.html | head -40`, `cat renderer/scripts/navigation.js`. Seguir exatamente o mesmo padrão (nome de canal `bridge:<metodo>`, classes de aba e de tela).

- [ ] **Step 2: `main.js` e `preload.js`** — acrescentar, no mesmo padrão dos métodos existentes:

```js
// main.js (junto dos outros ipcMain.handle)
ipcMain.handle('bridge:finishing_plan', (_e, params) => callPython('finishing_plan', params));
ipcMain.handle('bridge:finishing_apply', (_e, params) => callPython('finishing_apply', params));
```

```js
// preload.js (dentro do objeto exposto como window.powercut)
finishingPlan: (params) => ipcRenderer.invoke('bridge:finishing_plan', params),
finishingApply: (params) => ipcRenderer.invoke('bridge:finishing_apply', params),
```

Se a função que chama o Python em `main.js` tiver outro nome que `callPython`, usar o nome real.

- [ ] **Step 3: Tela em `renderer/index.html`** (nova aba "Acabamento" ao lado das existentes, e a tela):

```html
<section class="screen hidden" id="screenFinishing">
  <h2 class="screen-title">Acabamento</h2>
  <p class="screen-sub">Transições e efeitos POWER FX na timeline aberta. A original não é alterada.</p>
  <div class="segmented" id="finishingIntensity">
    <button class="seg" data-value="sutil">Sutil</button>
    <button class="seg active" data-value="viral">Viral</button>
    <button class="seg" data-value="insano">Insano</button>
  </div>
  <div class="finishing-music">
    <button class="btn-secondary" id="finishingMusicBtn">Casar com a música (opcional)</button>
    <span id="finishingMusicName">Nenhuma música</span>
  </div>
  <p class="finishing-preview" id="finishingPreview">—</p>
  <div class="finishing-actions">
    <button class="btn-primary" id="finishingApplyBtn">Aplicar acabamento</button>
    <button class="btn-secondary hidden" id="finishingAgainBtn">Gerar outra</button>
  </div>
  <div class="progress-bar"><div class="progress-fill" id="finishingFill" style="width:0%"></div></div>
  <p class="progress-status" id="finishingStatus"></p>
  <div class="finishing-result hidden" id="finishingResult"></div>
</section>
<script src="scripts/finishing.js"></script>
```

- [ ] **Step 4: `renderer/scripts/finishing.js`**

```js
(() => {
  const $ = (id) => document.getElementById(id);
  let intensity = 'viral';
  let musicPath = null;
  let seed = Math.floor(Math.random() * 100000);

  const params = () => ({ intensity, seed, music_path: musicPath });

  function resumoTexto(r) {
    const nomes = Object.entries(r.by_name || {}).map(([n, q]) => `${n.replace('PFX ', '')} ×${q}`).join(' · ');
    return `${r.transitions} transições e ${r.effects} efeitos${nomes ? ' — ' + nomes : ''}`;
  }

  async function atualizarPrevia() {
    $('finishingPreview').textContent = 'Lendo a timeline...';
    try {
      const r = await window.powercut.finishingPlan(params());
      $('finishingPreview').textContent = `"${r.timeline}": ${r.clips} clipes → ${resumoTexto(r)}`;
    } catch (e) {
      $('finishingPreview').textContent = e.message;
    }
  }

  async function aplicar() {
    $('finishingApplyBtn').disabled = true;
    $('finishingResult').classList.add('hidden');
    window.powercut.onProgress((data) => {
      const p = data && data.progress;
      if (!p || p.stage !== 'finishing') return;
      $('finishingFill').style.width = `${Math.round(p.percent * 100)}%`;
      $('finishingStatus').textContent = p.status;
    });
    try {
      const r = await window.powercut.finishingApply(params());
      const falhas = r.failed && r.failed.length ? `<br>Não aplicados: ${r.failed.join(', ')}` : '';
      const reserva = r.fallbacks ? `<br>${r.fallbacks} transições usaram a versão nativa do DaVinci.` : '';
      $('finishingResult').innerHTML = `Pronto em <b>${r.copy}</b>: ${resumoTexto(r)}.${reserva}${falhas}`;
      $('finishingResult').classList.remove('hidden');
      $('finishingAgainBtn').classList.remove('hidden');
    } catch (e) {
      $('finishingStatus').textContent = e.message;
    } finally {
      window.powercut.removeProgressListener();
      $('finishingApplyBtn').disabled = false;
    }
  }

  document.querySelectorAll('#finishingIntensity .seg').forEach((b) => b.addEventListener('click', () => {
    document.querySelectorAll('#finishingIntensity .seg').forEach((x) => x.classList.remove('active'));
    b.classList.add('active');
    intensity = b.dataset.value;
    atualizarPrevia();
  }));
  $('finishingApplyBtn').addEventListener('click', aplicar);
  $('finishingAgainBtn').addEventListener('click', () => { seed += 1; aplicar(); });
  $('finishingMusicBtn').addEventListener('click', async () => {
    const p = await window.powercut.pickMusic?.();
    if (p) { musicPath = p; $('finishingMusicName').textContent = p.split('/').pop(); atualizarPrevia(); }
  });
  document.addEventListener('powercut:screen', (e) => { if (e.detail === 'screenFinishing') atualizarPrevia(); });
})();
```

`pickMusic` e o evento `powercut:screen`: usar os nomes reais vistos no Step 1 (a escolha de música já existe na tela de corte; reaproveitar a mesma função do preload; a troca de tela: disparar `document.dispatchEvent(new CustomEvent('powercut:screen', {detail: id}))` em `navigation.js` se ainda não houver evento).

- [ ] **Step 5: Estilo** em `renderer/styles/screens.css`, reaproveitando as variáveis existentes:

```css
#screenFinishing .segmented { display: flex; gap: 8px; margin: 16px 0; }
#screenFinishing .seg { flex: 1; padding: 10px; border-radius: 10px; border: 1px solid var(--brand-separator, #2a2f38);
  background: transparent; color: #c9ccd1; font-weight: 600; cursor: pointer; }
#screenFinishing .seg.active { background: var(--brand-blue, #0643b1); color: #fff; border-color: transparent; }
.finishing-music { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; color: #9aa0a8; }
.finishing-preview { color: #c9ccd1; margin: 12px 0; font-variant-numeric: tabular-nums; }
.finishing-actions { display: flex; gap: 10px; margin-bottom: 14px; }
.finishing-result { margin-top: 12px; padding: 12px; border-radius: 10px; background: rgba(94,198,255,0.08); color: #e6e8eb; }
```

- [ ] **Step 6: Conferir no app** (`npm start` no projeto de testes): a aba aparece, a prévia mostra contagens, trocar intensidade muda os números, Aplicar cria `<nome> · Acabamento` e mostra o resumo, Gerar outra cria nova cópia com plano diferente. Tirar print da tela pelo computer-use (`app_screenshot` do Electron).

- [ ] **Step 7: Commit**

```bash
git add preload.js main.js renderer/index.html renderer/scripts/finishing.js renderer/styles/screens.css
git commit -m "Acabamento: aba na interface

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: Validação final e registro

**Files:**
- Modify: `docs/roadmap/backlog-hypecut.csv` (itens 22 e 23), `README.md` (seção "Acabamento POWER FX")

- [ ] **Step 1:** Suíte completa: `HYPECUT_SKIP_GUI_TESTS=1 python3 -m pytest -q` → tudo passa.
- [ ] **Step 2:** No projeto de testes, timeline de 20 clipes: aplicar Sutil, Viral e Insano; `get_image` em 4 pontos com transição e 4 com efeito. Anotar o que ficou fraco e ajustar constantes.
- [ ] **Step 3:** Pedir ao Higo para aplicar na timeline real ("carreata") pelo app e aprovar o visual. A cópia é nova; a original fica intacta (conferir com `describe_timeline` que a original tem os mesmos 82 itens).
- [ ] **Step 4:** Backlog: item 22 "Biblioteca POWER FX" e item 23 "Botão Acabamento" com status e o que falta; README com 6 linhas de uso (`python3 -m powerfx.instalar`, aba Acabamento, intensidades).
- [ ] **Step 5: Commit e push**

```bash
git add docs/roadmap/backlog-hypecut.csv README.md
git commit -m "Acabamento POWER FX: validação e documentação

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push
```

---

## Auto-revisão (feita)

- Cobertura da spec: botão e cópia (T8–T10), intensidades (T6, T10), Gerar outra/semente (T6, T10), biblioteca 6+6 (T3, T4), Pop Rabisco 6 técnicas (T4 Card Polaroid + T5), regras do planejador (T6), energia (T7), música/batida (T9), reservas (T2, T8), instalação automática (T9), erros e resumo (T8–T10), testes e validação visual (T2–T5, T11).
- Nomes conferidos entre tarefas: `PFX *` iguais em `transicoes.NOMES`, `efeitos.CAMERA`, `planner.TRANSICOES/IMPACTO/CALMO` e `applier.NATIVE_FALLBACK`.
- Pontos que dependem do Resolve real estão marcados com a conferência visual e com a decisão da Task 2.

---

## Addendum: pacotes Cinema Evento e FX Breakdown (Tasks 12–16)

Implementam o addendum da spec. Rodam **depois** da Task 11. Mesmas Global Constraints.

### Task 12: Pacote Cinema Evento

**Files:**
- Create: `powerfx/cinema.py`, `tests/test_powerfx_cinema.py`
- Modify: `powerfx/instalar.py` (`_carregar_modulos` importa `cinema` e `breakdown`; copiar `powerfx/lut/*.cube` para `~/Library/Application Support/PowerCut/POWER FX/LUT/`)

**Interfaces:**
- Produces: `registro.TRANSICOES["PFX Desfoque Rack"]`, `registro.EFEITOS["PFX Foco Revelação"]`, `registro.EFEITOS["PFX Câmera na Mão"]`, `registro.TITULOS["PFX Grão e Vinheta"]`; arquivo `powerfx/lut/PFX Cinema Frio.cube`; constante `instalar.LUTS` (pasta instalada).

- [ ] **Step 1: Teste que falha**

```python
from powerfx import registro, cinema  # noqa: F401


def test_cinema_registrado():
    assert "PFX Desfoque Rack" in registro.TRANSICOES
    assert {"PFX Foco Revelação", "PFX Câmera na Mão"} <= set(registro.EFEITOS)
    assert "PFX Grão e Vinheta" in registro.TITULOS


def test_desfoque_rack_tem_duas_entradas():
    texto = registro.TRANSICOES["PFX Desfoque Rack"]()
    assert "MainInput2 = InstanceInput" in texto and texto.count("{") == texto.count("}")
```

- [ ] **Step 2: Ver falhar**, depois **implementar `powerfx/cinema.py`**

```python
"""Cinema Evento: desfoque de lente, foco que revela, câmera na mão, grão e vinheta."""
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
```

- [ ] **Step 3: LUT "Cinema Frio"** — gerar com o MCP do DaVinci `generate_lut` (sombras para azul-petróleo, pretos esmagados, saturação 0,8, realces levemente quentes; 33 pontos) e copiar o `.cube` gerado para `powerfx/lut/PFX Cinema Frio.cube`. Conferir num clipe do projeto de testes com `get_image` antes e depois.

- [ ] **Step 4: Ver passar**, conferir no Resolve (projeto de testes) cada item com `get_image`, **commit**:

```bash
git add powerfx/cinema.py powerfx/lut tests/test_powerfx_cinema.py powerfx/instalar.py
git commit -m "POWER FX: pacote Cinema Evento (desfoque rack, foco, câmera na mão, grão, LUT)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 13: Pacote FX Breakdown

**Files:**
- Create: `powerfx/breakdown.py`, `powerfx/assets/poeira-1.png`, `powerfx/assets/poeira-2.png`, `tests/test_powerfx_breakdown.py`
- Modify: `powerfx/instalar.py` (copiar `powerfx/assets/*.png` para dentro de `Effects/POWER FX/` ao instalar)

**Interfaces:**
- Produces: `registro.TRANSICOES["PFX Stretch Wipe"]`, `["PFX Mosaico"]`; `registro.EFEITOS["PFX Bolinhas"]`, `["PFX Pixel Stretch"]`, `["PFX Ponto de Luz"]`, `["PFX Minimax"]`, `["PFX One Frame"]`, `["PFX Poeira"]`, `["PFX Partículas"]`.

- [ ] **Step 1: Texturas de poeira** — gerar duas imagens 16:9 com o MCP `gerar_imagem_flow` (`proporcao: "16:9"`, `pasta_destino: "/Users/higobodas/Claude/projetos/power-cut/powerfx/assets"`), prompt: "textura de poeira e riscos de filme antigo, partículas brancas finas e fios de cabelo, fundo totalmente preto, sem nenhum objeto, alto contraste, 4k". Renomear para `poeira-1.png` e `poeira-2.png`. Conferir com Read (imagem) que o fundo é preto puro.

- [ ] **Step 2: Teste que falha**

```python
from powerfx import registro, breakdown  # noqa: F401

TRANS = ["PFX Stretch Wipe", "PFX Mosaico"]
EFE = ["PFX Bolinhas", "PFX Pixel Stretch", "PFX Ponto de Luz", "PFX Minimax", "PFX One Frame", "PFX Poeira", "PFX Partículas"]


def test_breakdown_registrado():
    assert set(TRANS) <= set(registro.TRANSICOES)
    assert set(EFE) <= set(registro.EFEITOS)


def test_textos_bem_formados():
    for nome in TRANS:
        assert "MainInput2" in registro.TRANSICOES[nome]()
    for nome in EFE:
        texto = registro.EFEITOS[nome]()
        assert texto.count("{") == texto.count("}"), nome


def test_poeira_usa_caminho_do_template():
    assert "Setting:poeira-1.png" in registro.EFEITOS["PFX Poeira"]()
```

- [ ] **Step 3: Implementar `powerfx/breakdown.py`**

```python
"""FX Breakdown: técnicas de edição com efeito (equivalentes Fusion de plugins do After)."""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, macro, pub, prog
from powerfx.registro import transicao, efeito, p_transicao, pico
from powerfx.transicoes import _grupo, _ctrl
from powerfx.efeitos import fx_saida

P = p_transicao()
K = prog("Saida.Start", "Saida.InDur")
QUEDA = f"iif(time<Saida.Start,0,pow(1-{K},2))"  # 1 no início, some até o fim da duração


@transicao("PFX Stretch Wipe")
def stretch_wipe():
    """Uma linha varre da esquerda; à frente dela, a imagem nova; atrás, a coluna da borda esticada."""
    t = O()
    _ctrl(t, 1.0)
    t["Troca"] = tool("Custom", {
        "NumberIn1": IE(P),
        "Setup1": I("n1*1.2-0.1"),
        "RedExpression": I("if(x<s1, getr2d(x,y), if(x<s1+0.15, getr1d(s1+0.15,y), getr1d(x,y)))"),
        "GreenExpression": I("if(x<s1, getg2d(x,y), if(x<s1+0.15, getg1d(s1+0.15,y), getg1d(x,y)))"),
        "BlueExpression": I("if(x<s1, getb2d(x,y), if(x<s1+0.15, getb1d(s1+0.15,y), getb1d(x,y)))"),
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
        "Intermediate1": I("(floor(x/n1)+0.5)*n1"),
        "Intermediate2": I("(floor(y/(n1*w/h))+0.5)*(n1*w/h)"),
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
        "Intermediate1": I("(floor(x/n1)+0.5)*n1"),
        "Intermediate2": I("(floor(y/(n1*w/h))+0.5)*(n1*w/h)"),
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
    t["Claro"] = tool("LumaKeyer", {"Low": I(0.65), "High": I(1)}, (0, 0))
    t["Escorre"] = tool("DirectionalBlur", {"Type": I(0), "Angle": I(270), "Length": IE(f"0.25*Saida.Forca*{QUEDA}"),
                                            "Input": IS("Claro")}, (110, 0))
    t["Junta"] = tool("Merge", {"Background": IS("Claro", "Output"), "Foreground": IS("Escorre"),
                                "ApplyMode": I("Screen"), "PerformDepthMerge": I(0)}, (220, 0))
    t["Saida"] = fx_saida("Junta", {"Forca": uc_number("Força", 1.0, 0, 3)}, {"Forca": I(1.0)}, in_dur=14, pos=(330, 0))
    pubs = [pub("Claro", "Low", "Limiar de luz", 0.65), pub("Saida", "Forca", "Força", 1.0),
            pub("Saida", "InDur", "Duração (frames)", 14), pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_PixelStretch", t, pubs, "Saida", main_input=("Claro", "Input"))


@efeito("PFX Ponto de Luz")
def ponto_de_luz():
    """Ponto de luz/flare que acende e apaga (hotspot)."""
    t = O()
    t["Luz"] = tool("HotSpot", {"PrimaryCenter": IE("Saida.Pos"), "PrimaryStrength": IE(f"Saida.Forca*{QUEDA}"),
                                "PrimarySize": I(0.2)}, (0, 0))
    t["Saida"] = fx_saida("Luz", {"Forca": uc_number("Força", 1.0, 0, 3)}, {"Forca": I(1.0), "Pos": I((0.7, 0.7))},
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
    u = {"Quadros": uc_number("Quadros", 2, 1, 6, integer=True), "Modo": uc_number("Modo (0 negativo, 1 contraste, 2 branco)", 0, 0, 2, integer=True)}
    t["Saida"] = fx_saida("Fx", u, {"Quadros": I(2), "Modo": I(0)}, in_dur=0, pos=(110, 0))
    pubs = [pub("Saida", "Quadros", "Quadros", 2), pub("Saida", "Modo", "Modo (0 negativo, 1 contraste, 2 branco)", 0),
            pub("Saida", "Start", "Início (frame)", 0)]
    return macro("PFX_OneFrame", t, pubs, "Saida", main_input=("Fx", "Image1"))


@efeito("PFX Poeira")
def poeira():
    """Poeira e riscos de filme por cima do clipe (texturas próprias, modo Screen, alterna a cada 2 quadros)."""
    t = O()
    t["P1"] = tool("Loader", {"Clip": I("Setting:poeira-1.png")}, (0, 60))
    t["P2"] = tool("Loader", {"Clip": I("Setting:poeira-2.png")}, (0, 100))
    t["Alterna"] = tool("Dissolve", {"Mix": IE("iif(floor(time/2)%2==0,0,1)"), "Background": IS("P1"), "Foreground": IS("P2")}, (110, 80))
    t["Ajusta"] = tool("Transform", {"Center": IE("Point(0.5+0.01*sin(time*97), 0.5+0.01*sin(time*61))"),
                                     "Size": I(1.05), "Input": IS("Alterna")}, (220, 80))
    t["Junta"] = tool("Merge", {"Foreground": IS("Ajusta"), "ApplyMode": I("Screen"),
                                "Blend": IE("Saida.Forca"), "PerformDepthMerge": I(0)}, (330, 0))
    t["Saida"] = fx_saida("Junta", {"Forca": uc_number("Intensidade", 0.6, 0, 1)}, {"Forca": I(0.6)}, in_dur=0, pos=(440, 0))
    return macro("PFX_Poeira", t, [pub("Saida", "Forca", "Intensidade", 0.6)], "Saida", main_input=("Junta", "Background"))


@efeito("PFX Partículas")
def particulas():
    """Faíscas/rastros que passam pela tela (pEmitter -> pRender), por cima do clipe."""
    t = O()
    t["Emissor"] = tool("pEmitter", {"Number": IE("80*Saida.Forca"), "Lifespan": I(20), "Velocity": I(0.6),
                                     "Angle": I(200), "AngleVariance": I(25), "Size": I(0.4),
                                     "Style": I("ParticleStyleBlob"), "RegionType": I("RectangleRegion")}, (0, 60))
    t["Render"] = tool("pRender", {"UseFrameFormatSettings": I(1), "MotionBlur": I(1), "Input": IS("Emissor")}, (110, 60))
    t["Brilho"] = tool("SoftGlow", {"Gain": I(1.5), "Input": IS("Render")}, (220, 60))
    t["Junta"] = tool("Merge", {"Foreground": IS("Brilho"), "ApplyMode": I("Screen"), "PerformDepthMerge": I(0)}, (330, 0))
    t["Saida"] = fx_saida("Junta", {"Forca": uc_number("Quantidade", 1.0, 0, 3)}, {"Forca": I(1.0)}, in_dur=0, pos=(440, 0))
    return macro("PFX_Particulas", t, [pub("Saida", "Forca", "Quantidade", 1.0)], "Saida", main_input=("Junta", "Background"))
```

Notas para quem implementar (conferir no `FusionToolReference.md` via `get_docs` e corrigir só o ID, sem mudar a ideia): IDs de controle do `HotSpot` (`PrimaryCenter`, `PrimaryStrength`, `PrimarySize`), do `ErodeDilate` (`XAmount`, `Filter`), do `pEmitter` (`Number`, `Lifespan`, `Velocity`, `Angle`, `Style`, `RegionType`), do `LumaKeyer` (`Low`, `High`) e o valor de `ApplyMode` do `Merge` para Screen. No `PFX Stretch Wipe`, as entradas da transição ligam em `Image1` (sai) e `Image2` (entra) do Custom Tool: confirmar na Task 2 que um GroupOperator aceita `MainInput` apontando para entradas `Image1/Image2`.

- [ ] **Step 4: Ver passar**; conferir cada item no Resolve com `get_image` (quadros 0, 1, 2, 8); **commit**:

```bash
git add powerfx/breakdown.py powerfx/assets tests/test_powerfx_breakdown.py powerfx/instalar.py
git commit -m "POWER FX: pacote FX Breakdown (stretch wipe, mosaico, bolinhas, one frame, poeira, partículas...)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 14: Planejador com estilos

**Files:**
- Modify: `hypecut/finishing/planner.py`, `tests/test_finishing_planner.py`

**Interfaces:**
- Produces: `plan(clips, fps, intensity="viral", beats=None, seed=0, style="viral") -> list[Action]`; `ESTILOS: dict[str, dict]` com chaves `"viral"`, `"cinema"`, `"breakdown"`; nova `Action.kind == "look"` (`clip_index=-1`, `name="PFX Cinema Frio"`) só no estilo cinema.

- [ ] **Step 1: Testes que falham** (acrescentar)

```python
from hypecut.finishing.planner import ESTILOS


def test_estilo_cinema_abre_com_whip_e_foco():
    acoes = plan(_clips(20), FPS, "viral", seed=1, style="cinema")
    trans = _trans(acoes)
    assert trans and trans[0].clip_index == 0 and trans[0].name == "PFX Whip Pan"
    assert any(a.kind == "effect" and a.clip_index == 0 and a.name == "PFX Foco Revelação" for a in acoes)
    assert any(a.kind == "look" for a in acoes)
    assert {a.name for a in trans} <= set(ESTILOS["cinema"]["transicoes"])


def test_breakdown_one_frame_so_na_batida_e_nao_seguido():
    clips = _clips(40, energia=0.9)
    batidas = [c.start for c in clips[::2]]
    acoes = plan(clips, FPS, "insano", beats=batidas, seed=2, style="breakdown")
    one = sorted(a.clip_index for a in acoes if a.name == "PFX One Frame")
    assert one and all(clips[i].start in batidas for i in one)
    assert all(b - a > 1 for a, b in zip(one, one[1:]))


def test_estilo_desconhecido():
    import pytest
    with pytest.raises(ValueError):
        plan(_clips(3), FPS, style="xyz")
```

- [ ] **Step 2: Implementar** — trocar as constantes fixas por `ESTILOS` e usar o estilo:

```python
ESTILOS = {
    "viral": {"transicoes": TRANSICOES, "impacto": IMPACTO, "calmo": [CALMO], "look": None},
    "cinema": {"transicoes": ["PFX Whip Pan", "PFX Desfoque Rack"],
               "impacto": ["PFX Câmera na Mão"], "calmo": [CALMO, "PFX Foco Revelação"], "look": "PFX Cinema Frio"},
    "breakdown": {"transicoes": ["PFX Stretch Wipe", "PFX Mosaico", "PFX Glitch RGB", "PFX Flash Branco"],
                  "impacto": ["PFX Minimax", "PFX Bolinhas", "PFX Pixel Stretch", "PFX Ponto de Luz"],
                  "calmo": ["PFX Poeira"], "look": None},
}
```

Em `plan(...)`: `cfg = ESTILOS[style]` (erro `ValueError` se não existir); usar `cfg["transicoes"]` no sorteio de transição e `cfg["impacto"]`/`cfg["calmo"]` nos efeitos. Regras extras:
- `style == "cinema"`: se houver ≥ 2 clipes, a ação `transition` do corte 0 é sempre `PFX Whip Pan` (inserida antes das sorteadas, e o corte 0 sai dos candidatos); o clipe 0 recebe `effect` `PFX Foco Revelação`; no fim, `Action("look", -1, cfg["look"])`.
- `style == "breakdown"`: antes do laço de efeitos, para cada clipe cujo `start` está numa batida (ou, sem batidas, `energy >= 0.8`), acrescentar `effect` `PFX One Frame`, pulando se o clipe anterior já recebeu One Frame; esses clipes não recebem outro efeito de impacto.

- [ ] **Step 3: Ver passar** (todos os testes do planejador) e **commit**:

```bash
git add hypecut/finishing/planner.py tests/test_finishing_planner.py
git commit -m "Acabamento: estilos Viral, Cinema Evento e FX Breakdown no planejador

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 15: Aplicador com look (LUT) e estilo na ponte e na tela

**Files:**
- Modify: `hypecut/finishing/applier.py`, `tests/test_finishing_applier.py`, `bridge.py`, `renderer/index.html`, `renderer/scripts/finishing.js`

**Interfaces:**
- Consumes: `Action.kind == "look"`, `instalar.LUTS`.
- Produces: `apply(timeline_copy, actions, comps_dir, luts_dir=None)`; resumo ganha `"look": str | None`. Ponte aceita `style` nos params de `finishing_plan`/`finishing_apply`.

- [ ] **Step 1: Teste que falha** (no `Item` falso, acrescentar `def SetLUT(self, node, path): self.lut = path; return True`)

```python
def test_look_aplica_lut_em_todos(tmp_path):
    itens = [Item(0, 48), Item(48, 96)]
    for i in itens:
        i.SetLUT = (lambda it: (lambda node, path: setattr(it, "lut", path) or True))(i)
    (tmp_path / "PFX Cinema Frio.cube").write_text("x")
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], str(tmp_path), str(tmp_path))
    assert r["look"] == "PFX Cinema Frio"
    assert all(i.lut.endswith("PFX Cinema Frio.cube") for i in itens)
```

- [ ] **Step 2: Implementar** em `apply`: tratar `kind == "look"` antes do laço — para cada item, `item.SetLUT(1, os.path.join(luts_dir, name + ".cube"))`; `r["look"] = name` se ao menos um aplicou, senão anotar em `failed`. Assinatura `apply(timeline_copy, actions, comps_dir, luts_dir=None)` com `luts_dir` padrão `comps_dir`.

- [ ] **Step 3: Ponte** — repassar `params.get("style", "viral")` para `planner.plan(..., style=...)` em `_montar_plano`, e `instalar.LUTS` para `applier.apply`.

- [ ] **Step 4: Tela** — acima da intensidade, um segundo seletor (mesmo componente `.segmented`):

```html
<div class="segmented" id="finishingStyle">
  <button class="seg active" data-value="viral">Viral</button>
  <button class="seg" data-value="cinema">Cinema Evento</button>
  <button class="seg" data-value="breakdown">FX Breakdown</button>
</div>
```

Em `finishing.js`: variável `style = 'viral'`, incluída em `params()`, com o mesmo tratamento de clique da intensidade (troca `.active`, chama `atualizarPrevia()`). No resumo, se `r.look`, acrescentar `" + look " + r.look.replace('PFX ', '')`.

- [ ] **Step 5: Testes, conferência no app e commit**

```bash
HYPECUT_SKIP_GUI_TESTS=1 python3 -m pytest -q
git add hypecut/finishing/applier.py tests/test_finishing_applier.py bridge.py renderer/index.html renderer/scripts/finishing.js
git commit -m "Acabamento: estilos na ponte e na tela, look por LUT

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 16: Validação dos estilos novos

- [ ] Projeto de testes, timeline de 20 clipes: aplicar Cinema Evento e FX Breakdown (Viral e Insano), `get_image` em 4 transições e 4 efeitos de cada; conferir que o look aparece em todos os clipes do Cinema Evento.
- [ ] Higo testa na timeline real e aprova.
- [ ] Backlog: item 24 "Estilos Cinema Evento e FX Breakdown"; README: uma linha por estilo.
- [ ] Commit e push.
