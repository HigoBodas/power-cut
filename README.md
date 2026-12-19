# Power Cut

> Automatic viral-style video cutting for DaVinci Resolve, driven by visual analysis of your clips.

Power Cut (antes HypeCut) monta cortes rápidos para vídeos curtos a partir
dos seus clipes. Ele analisa o que aparece na imagem (mudança de cena,
movimento, rostos, enquadramento), dá uma nota para cada trecho com três
motores de pontuação, gera opções de corte com nota e cor e monta a
timeline escolhida direto no projeto aberto do DaVinci Resolve.

Também pode alinhar os cortes à batida da música e gerar legendas `.srt`
a partir do áudio (opcional, usa um servidor de transcrição).

## O que você precisa

- macOS (testado em Apple Silicon).
- DaVinci Resolve **Studio**. A versão gratuita não libera a API de
  scripting que o Power Cut usa.
- Python 3.10 ou mais novo.
- `ffmpeg` no PATH (`brew install ffmpeg`).
- Node.js 18+ só se for usar a interface nova em Electron.

## Instalação

```bash
git clone https://github.com/HigoBodas/power-cut.git
cd power-cut
python3 -m pip install -r requirements.txt
python3 -m pip install -e .
```

A instalação editável (`pip install -e .`) deixa o pacote `hypecut`
disponível para o script que roda dentro do Resolve.

Interface em Electron (opcional):

```bash
npm install
```

### Configuração (só para legendas)

A transcrição usa o Whisper por um servidor OmniRoute. Copie o modelo e
preencha a sua chave:

```bash
cp .env.example .env
```

O `.env` fica fora do git. Sem ele, o corte automático funciona
normalmente; só as legendas ficam indisponíveis.

## Como usar

1. Abra o DaVinci Resolve Studio com um projeto e os clipes na Media Pool.
2. Abra o Power Cut de um destes jeitos:

   App em Python:

   ```bash
   python3 -m hypecut.gui.app
   ```

   Interface em Electron:

   ```bash
   npm start
   ```

   Dentro do Resolve: copie `hypecut/resolve_launcher.py` para
   `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/HypeCut.py`
   e use **Workspace > Scripts > HypeCut**.

3. Escolha os clipes, a duração e o estilo, e clique em analisar.
4. Compare as opções geradas (nota de 0 a 100, com cor) e escolha uma. A
   timeline é criada no projeto do Resolve.

Legenda de um arquivo pela linha de comando:

```bash
python3 scripts/gerar_legendas.py caminho/do/video.mp4
```

### App do macOS com ícone

```bash
./scripts/build_macos_app.sh
cp -R HypeCut.app /Applications/
```

O script gera o lançador com o Python desta máquina. O `HypeCut.app` que
vem no repositório acha a própria pasta sozinho; para trocar o Python,
defina `HYPECUT_PYTHON` no `.env` ou no ambiente.

## Acabamento POWER FX

Acabamento põe transições, efeitos de câmera e títulos Pop Rabisco na timeline sem mexer na original.

1. Instale a biblioteca uma vez com `python3 -m powerfx.instalar` (o app também instala sozinho antes de aplicar).
2. Abra a tela **Acabamento** na home do app e veja a prévia com as contagens.
3. Escolha a intensidade: **Sutil**, **Viral** ou **Insano**. Opcional: clique em **Casar com a música** e escolha o arquivo da música (assume que a música começa no início da timeline).
4. **Aplicar acabamento** cria a cópia `<timeline> · Acabamento`; a timeline original fica intacta.
5. **Gerar outra** cria outra cópia da original com outro plano, para comparar.

Estilos de acabamento:

1. **Viral**: transições rápidas e efeitos de câmera (o padrão).
2. **Cinema Evento**: abre com Whip Pan e foco revelando, desfoque entre cenas, câmera na mão e o look PFX Cinema Frio (LUT) em todos os clipes.
3. **FX Breakdown**: Stretch Wipe, Mosaico, One Frame na batida, Minimax, Bolinhas, Pixel Stretch, Ponto de Luz, Poeira e Partículas.

## Highlights de drone

Highlights de drone acha os melhores trechos dos clipes de drone (nome começando com `DJI`; sem drone, usa todos os clipes) e monta uma cópia da timeline, sem mexer na original.

1. Abra a timeline no DaVinci e entre na tela **Highlights de drone**.
2. Escolha a **Duração** (30, 60 ou 90 s) e o tamanho da **Cena** (3, 4 ou 5 s). Opcional: **Look Cinema Frio**.
3. **Montar highlights** cria a cópia `<timeline> · Highlights`. Cada clipe é analisado (brilho, nitidez e estabilidade); trechos escuros ou tremidos ficam de fora, assim como os 3 s de decolagem e pouso.
4. O vídeo fecha com um momento especial de 6 s (o maior pico de luz, como fogos; sem pico, o melhor trecho).

A análise de timelines grandes leva alguns minutos; a prévia guarda as medidas, então montar logo depois é rápido.

## Testes

```bash
pytest
```

Sem tela (por exemplo, em CI), pule os testes de interface:

```bash
HYPECUT_SKIP_GUI_TESTS=1 pytest
```

## Estrutura

| Pasta | O que tem |
|---|---|
| `hypecut/` | motor: detecção de cena, pontuação, ritmo, timeline, conexão com o Resolve |
| `hypecut/gui/` | app em Python (CustomTkinter) |
| `main.js`, `renderer/`, `bridge.py` | interface em Electron e a ponte com o motor |
| `scripts/` | build do app, legendas, análise de vídeo de referência |
| `tests/` | testes automatizados |
| `docs/` | especificação, planos, pesquisa e marca |

## Licença

MIT. Veja [LICENSE](LICENSE).
