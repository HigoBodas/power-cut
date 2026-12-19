# Referências de edição enviadas pelo Higo (19/12/2026)

Análise quadro a quadro feita no navegador. Só técnica: nenhuma arte, marca ou
trecho de vídeo dos autores entra no Power Cut.

## 1. Post de motion institucional (carrossel, 8 vídeos, @bragamotion)

Abertura de campanha escolar. Fundo azul com grade, lettering grande arredondado,
fotos em moldura branca inclinadas, rabiscos (estrelas, asterisco, linha
ondulada, zigue-zague), número gigante com riscos embaixo, faixa de cor que
revela o texto, prédio e mochila em 3D (C4D).

→ Pacote **Pop Rabisco** (spec principal). O 3D fica de fora.

## 2. "AE: Effects Breakdown" (reel, 18 s, @stproductions_co sobre edição de snowboard)

Lista que aparece no vídeo, na ordem, com o equivalente possível no DaVinci:

| # | Efeito no After | O que faz | No Fusion (POWER FX) | Viável |
|---|---|---|---|---|
| 1 | CC Ball Action | imagem vira grade de bolinhas | `PFX Bolinhas`: Custom Tool, tamanho da bolinha pela luz da célula | sim |
| 2 | Pixel Sorter | pixels claros "escorrem" em faixas | `PFX Pixel Stretch`: máscara das partes claras + Directional Blur longo | aproximado |
| 3 | Sapphire S_Hotspots | pontos de luz/brilho que piscam | `PFX Ponto de Luz`: Hot Spot do Fusion + brilho | sim |
| 4 | Mosaic | pixelado | `PFX Mosaico`: Custom Tool quantizando x,y (efeito e transição) | sim |
| 5 | Stretch Wipe | a imagem estica a partir de uma linha que varre | `PFX Stretch Wipe` (transição): Custom Tool amostrando a coluna da borda | sim |
| 6 | Sapphire S_Shake | tremor | já previsto: `PFX Tremor` | sim |
| 7 | Dust Overlay | poeira e riscos de filme por cima | `PFX Poeira`: texturas próprias geradas no Google Flow (0 crédito) + Loader `Setting:` + modo Screen | sim |
| 8 | Minimax | engrossa/blocos de luz (estilizado) | `PFX Minimax`: Erode/Dilate | sim |
| 9 | One Framers | um quadro solto de efeito na batida | `PFX One Frame`: 1 a 2 quadros de inversão/limiar/branco | sim |
| 10 | Trapcode Particular | partículas | `PFX Partículas`: pEmitter → pRender (faíscas, neve, rastros) | sim (mais pesado) |

Estilo: corte muito rápido na batida, efeito "de um quadro", textura de filme.

## 3. Vídeo de evento cinematográfico (reel, 37 s, @bogdanivanovspb, conferência)

| Momento | O que acontece | Nome da técnica |
|---|---|---|
| 0,0–0,5 s (abertura) | câmera passa rápido do painel com logo para o salão, com borrão forte de movimento | **whip pan** de câmera (feito na gravação) + motion blur |
| 0,5–2,5 s | plano aberto do salão, câmera avançando devagar | **push-in** lento |
| 2,8–6 s | closes de pessoas, alguns entrando em foco | **rack focus** (desfoca e foca) |
| 20 s, 32 s | plano muito desfocado/colado no objeto usado como ponte entre cenas | **transição por desfoque** (defocus) |
| ao longo | contraluz, silhuetas, pretos fundos, tom frio azulado, pouca saturação, brilho suave nas luzes, grão | **look cinema frio**: grade teal/azul, halation, grão, vinheta |
| ritmo | planos de 0,5 a 1,5 s, muitos closes, câmera na mão | corte rítmico + **câmera na mão** |

→ Pacote **Cinema Evento** (addendum da spec).
