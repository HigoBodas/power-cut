# Prompts para Geração de Vídeo (Estilo "Neon Glitch Tech")

Como certos elementos gráficos de fundo (formas abstratas 3D flutuantes, ambiência cibernética orgânica) do vídeo de referência são demasiadamente complexos para recriar apenas com efeitos de texto no Resolve (Fusion), a melhor solução é gerar esse fundo via IA e utilizá-lo como "b-roll" em loop atrás da pessoa ou atrás dos letreiros.

Abaixo estão os prompts estruturados para copiar e colar nas ferramentas de geração visual do Google.

---

## 1. Prompt de Imagem (Para Gemini / Imagen 3)

**Objetivo:** Gerar o *styleframe* inicial, a base visual para o vídeo.

> **Prompt:**
> "A highly detailed, 3D abstract motion graphic background, futuristic cyberpunk tech aesthetic. Floating, softly glowing geometric and organic holographic shapes in a deep void. The color palette is dominated by dark obsidian blacks, deep cyber-purples, and vivid neon pink and cyan accents. Subtle scanlines and chromatic aberration artifacts are present. The composition has depth of field, with some shapes out of focus in the foreground, creating a cinematic, high-tech hacker vibe. No text, clean composition."

---

## 2. Prompt de Vídeo (Para Google Flow / Veo em labs.google/flow)

**Objetivo:** Animar a imagem gerada acima para criar o *loop* de fundo (5 a 10 segundos).

> **Passo a passo:**
> 1. Faça o upload da imagem gerada no passo anterior como **imagem de referência (First Frame)**.
> 2. Cole o prompt de vídeo abaixo.

> **Prompt de Vídeo:**
> "The abstract 3D geometric shapes slowly float and rotate in mid-air in a seamless, mesmerizing loop. The neon purple and cyan glows pulse softly. A subtle digital glitch effect and scanlines occasionally ripple across the screen. The camera movement is extremely slow and smooth, drifting slightly forward to create a sense of deep 3D space. Keep the motion continuous and ambient, suitable for a looping background behind a speaker."

---

## Como usar na edição
Após gerar e baixar o vídeo no Google Flow:
1. Jogue esse vídeo na sua *Timeline* do DaVinci Resolve, na track de vídeo logo abaixo das suas legendas ou do apresentador recortado (caso use *magic mask*).
2. Se o vídeo for curto (ex: 5 segundos), você pode duplicá-lo e aplicar uma transição de *Cross Dissolve* ou usar a função *Ping-Pong/Reverse* de velocidade no Resolve para criar um loop infinito perfeito.
