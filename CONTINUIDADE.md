# Power Cut: onde parou

Atualizado em 2026-12-19.

## Estado

- Branch `feat/power-fx`: **Acabamento POWER FX** pronto e revisado. Tem 168 testes passando e foi verificado ao vivo no DaVinci 21.2.1, projeto `POWER FX - Testes`. Ainda **não entrou em `main`**: o merge espera a aprovação visual do Higo.
- O que tem:
  - biblioteca PFX de transições, efeitos e títulos (Fusion), instalada no DaVinci;
  - aba **Acabamento** no app com estilo (Viral / Cinema Evento / FX Breakdown), intensidade (Sutil / Viral / Insano) e música opcional;
  - aplica numa cópia `<timeline> · Acabamento N`; a original nunca muda;
  - pacotes à mão no DaVinci: Pop Rabisco, Cinema Evento (com LUT `PFX Cinema Frio`) e FX Breakdown.
- Spec: `docs/superpowers/specs/2026-12-19-acabamento-power-fx-design.md`. Plano: `docs/superpowers/plans/2026-12-19-acabamento-power-fx.md`.

## Highlights de drone (ramo `feat/drone-highlights`, feito a partir de `feat/power-fx`)

- Cartão "Highlights de drone" ligado. Ele mede cada clipe de drone (DJI) a 4 fps: brilho, nitidez e movimento por `phaseCorrelate`.
- Escolhe janelas de 4 s firmes e nítidas, uma por clipe por rodada, e fecha com um "momento especial", um pico de luz (fogos) que não estoura a tela.
- Monta a cópia `<timeline> · Highlights N`.
- Código: `hypecut/drone_highlights.py`, `hypecut/ferramentas.py` (acha o ffmpeg fora do PATH), handlers `drone_plan`/`drone_apply` em `bridge.py`, tela `renderer/scripts/drone.js`.
- Testado ao vivo em 2026-12-19 na timeline "drone" do Higo (MAYCK - CAMARA): 15 cenas, 62 s, 0 falhas, com PATH mínimo. Revisão aprovada. 209 testes passando.

## Próximos passos

1. O Higo testa numa timeline real: reabrir o Power Cut pelo DaVinci, aba Acabamento, Aplicar. Depois aprova o visual.
2. Com o OK dele: merge de `feat/power-fx` em `main` e push.
3. Pendências pequenas que ficaram de fora:
   - incluir `GetLeftOffset` na chave do cache de energia;
   - tratar o evento `error` do processo Python em `main.js`;
   - o 0.5 de uma medição falha fica guardado no cache;
   - a tela de Acabamento não mostra os avisos separados do status.

## Fatos do DaVinci que valem ouro

- Um Loader com PNG dentro de um efeito da página Edit **derruba o Resolve**. Por isso a regra é não usar Loader; há um teste que garante isso.
- Efeitos da página Edit rodam na resolução do clipe. Os geradores pegam Width/Height de `Orig.Input.OriginalWidth/OriginalHeight`.
- `SetLUT` só aceita LUT dentro da pasta LUT do Resolve; o caminho usado é `PowerCut/<nome>.cube`. Com grade remota a cópia mudaria a original, então o look é pulado.
- `InsertFusionTitleIntoTimeline` sempre insere na V1. No Fusion, `sin`/`cos` usam radianos. `XScale` do FastNoise é frequência (maior = mais fino).
- A ponte Python não recarrega junto com o renderer: depois de mudar `bridge.py`, é preciso reiniciar o app.
