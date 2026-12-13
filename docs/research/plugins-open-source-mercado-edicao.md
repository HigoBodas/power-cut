# Pesquisa: Plugins e Ferramentas Open Source do Mercado de Edição

Este documento cataloga projetos open source populares no ecossistema de vídeo e edição, focando em ferramentas de melhoria e pós-produção que poderiam ser integradas à arquitetura Python/Electron do PowerCut no futuro. 

A prioridade foi dada a bibliotecas Python CLI/Standalone que podem ser acionadas facilmente pelo `bridge.py`, em vez de plugins binários nativos que ficariam presos a um único NLE.

---

## 1. Melhoria e Limpeza de Áudio (Denoise/Enhancement)
Ferramentas para isolar voz, remover ruído de fundo ou equalizar áudios automaticamente.

*   **[Noisereduce](https://github.com/timsainb/noisereduce)**
    *   **Licença:** MIT
    *   **Descrição:** Biblioteca Python clássica e super leve para redução de ruído via spectral gating.
    *   **Viabilidade:** **Altíssima.** Puramente Python, super simples de integrar ao `bridge.py` usando `scipy` ou `librosa`. Roda em CPU tranquilamente.
    *   **Situações comuns de aplicar:**
        - Limpar o chiado (hiss) contínuo do pré-amplificador de um microfone de lapela.
        - Reduzir o zumbido de ar condicionado que vazou na gravação de uma entrevista em estúdio.

*   **[Denoiser (Facebook Research)](https://github.com/facebookresearch/denoiser)**
    *   **Licença:** CC-BY-NC 4.0 (Atenção para uso comercial)
    *   **Descrição:** Modelo deep learning em PyTorch focado em real-time speech enhancement (isolar voz humana em tempo real).
    *   **Viabilidade:** **Média-Alta.** Excelente qualidade, mas introduz dependência pesada (PyTorch). Exigiria empacotar/baixar modelos de deep learning, mas é perfeitamente acionável via IPC.
    *   **Situações comuns de aplicar:**
        - Salvar um áudio de vlog gravado na rua onde o vento e o trânsito estão abafando a voz do criador.
        - Restaurar o áudio de um depoimento gravado em restaurante barulhento, focando só na frequência da voz alvo.

*   **[ClearerVoice-Studio](https://github.com/modelscope/ClearerVoice-Studio)**
    *   **Licença:** Apache 2.0
    *   **Descrição:** Toolkit estado-da-arte para extração de voz alvo, separação de falantes e super-resolução de áudio.
    *   **Viabilidade:** **Média.** Muito robusto, mas focado em pipelines de IA mais densos.
    *   **Situações comuns de aplicar:**
        - Um podcast gravou duas pessoas num mesmo microfone direcional e o editor precisa separar as trilhas de cada um pra mixar.
        - Restaurar um áudio antigo de baixa qualidade (ex: ligação de telefone a 8kHz) dando "upscale" nas frequências para soar como gravado em estúdio.

## 2. Estabilização de Vídeo
Algoritmos que analisam o optical flow para remover trepidação da câmera.

*   **[VidStab](https://github.com/AdamSpannbauer/python_video_stab)**
    *   **Licença:** MIT
    *   **Descrição:** Biblioteca Python dedicada especificamente à estabilização de vídeos usando primitivas clássicas do OpenCV.
    *   **Viabilidade:** **Altíssima.** Como o PowerCut já usa OpenCV no bridge, integrar o VidStab seria quase trivial. Não requer GPU e é super eficiente para uso desktop.
    *   **Situações comuns de aplicar:**
        - Suavizar a trepidação (micro-jitter) de um clipe de b-roll gravado com o celular na mão sem gimbal.
        - Travar um plano estático gravado num tripé que sofreu leve vibração por causa do vento.

*   **[Stabilo](https://github.com/rfonod/stabilo)**
    *   **Licença:** MIT
    *   **Descrição:** Biblioteca avançada que permite usar tanto feature matching clássico (SIFT) quanto deep learning (LoFTR) para estabilização, além de mascarar objetos em movimento.
    *   **Viabilidade:** **Alta.** Muito modular e com suporte opcional a CUDA para escalar caso o usuário tenha placa de vídeo compatível.
    *   **Situações comuns de aplicar:**
        - Estabilizar uma cena urbana complexa pedindo pro algoritmo "ignorar os carros que estão passando" na hora de calcular o movimento do cenário (usando as máscaras de exclusão).
        - Seguir de forma super estável um corredor numa prova de maratona (object trajectory stabilization).

## 3. Remoção de Fundo e Chroma Key Automático (Rotoscopia)
Separação do objeto principal sem necessidade de tela verde.

*   **[backgroundremover](https://github.com/nadermx/backgroundremover)** (Baseado no `rembg`)
    *   **Licença:** MIT
    *   **Descrição:** Ferramenta CLI muito popular que usa redes neurais para gerar máscaras alpha (transparência) de imagens e vídeos automaticamente.
    *   **Viabilidade:** **Média.** O código Python é fácil de chamar via `bridge.py`, mas remover fundo de vídeo frame a frame (gerando WebP ou MOV com canal alpha) é computacionalmente caríssimo em CPU. Para uma "suíte", precisaria rodar via GPU (CUDA/MPS) para a experiência do usuário não ser frustrante.
    *   **Situações comuns de aplicar:**
        - Recortar um youtuber do seu quarto bagunçado para aplicar um estúdio virtual (motion graphics) no fundo.
        - Fazer um efeito "pop out" de thumb para vídeo, colocando o texto *atrás* da pessoa sem precisar mascarar frame a frame.

*   **[mediapipe_video_bg_removal](https://github.com/nurbxfit/mediapipe_video_bg_removal)**
    *   **Licença:** MIT
    *   **Descrição:** Usa a segmentação de selfie do Google MediaPipe para extrair pessoas do fundo.
    *   **Viabilidade:** **Altíssima.** O MediaPipe já é otimizado para rodar incrivelmente rápido na CPU (nós já usamos/podemos usar para face tracking). Menos preciso que modelos enormes de IA, mas excelente para protótipos de rotoscopia no desktop.
    *   **Situações comuns de aplicar:**
        - Um streamer quer aplicar aquele efeito de "borrão extremo" falso (portrait mode) apenas no fundo durante uma live ou corte rápido.
        - Inserir grafismos leves ou letreiros entre a pessoa (busto falante) e a parede.

## 4. Upscaling e Super Resolução de Vídeo
Aumentar a resolução do vídeo (ex: 720p para 4k) recuperando detalhes reais.

*   **[Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN)**
    *   **Licença:** BSD 3-Clause
    *   **Descrição:** O padrão ouro open source da atualidade para upscaling de imagens e vídeos com IA.
    *   **Viabilidade:** **Média-Baixa (para desktop normal).** Embora existam binários portáteis em C++ (`realesrgan-ncnn-vulkan`) perfeitos para integração de linha de comando, o tempo de renderização em placas de vídeo parrudas já é lento; em notebooks comuns, fazer upscale de vídeos longos é impraticável sem frustrar o usuário.
    *   **Situações comuns de aplicar:**
        - O cliente enviou um vídeo em 720p super comprimido de WhatsApp e o editor precisa entregar um master em 4K.
        - Salvar um take que foi gravado aberto demais (wide) permitindo dar um zoom-in brusco de 200% na pós sem pixelar.

*   **[Video2X](https://github.com/k4yt3x/video2x)**
    *   **Licença:** GPL-3.0
    *   **Descrição:** Uma ferramenta "all-in-one" que encapsula diversos algoritmos (Waifu2x, Real-ESRGAN, RIFE) para upscaling e interpolação de frames.
    *   **Viabilidade:** Excelente como referência arquitetural de como gerenciar FFmpeg + modelos de IA em Python, mas esbarra no mesmo limite de performance citado acima.
    *   **Situações comuns de aplicar:**
        - Transformar um arquivo antigo a 30fps para impressionantes 60fps lisos usando interpolação óptica (RIFE).
        - Restaurar animações e animes 2D (usando Waifu2x) removendo ruídos JPG e duplicando o tamanho com arestas perfeitas.

## 5. Color Grading e Color Match Automático
Acertar o balanço de branco, contraste ou aplicar estilos cinemáticos copiados de outra referência.

*   **[color-matcher](https://github.com/hahnec/color-matcher)**
    *   **Licença:** MIT
    *   **Descrição:** Uma biblioteca fantástica que extrai a paleta e colorimetria de uma imagem de "referência" e aplica matematicamente no seu material (Color Transfer).
    *   **Viabilidade:** **Altíssima.** Pura matemática sobre arrays NumPy. Rápido, leve, fácil de adaptar no `bridge.py` para gerar uma "LUT procedimental" que o DaVinci possa ler depois, ou pintar o proxy.
    *   **Situações comuns de aplicar:**
        - Igualar a cor de clipes gravados em câmeras diferentes (ex: A-cam Sony e B-cam iPhone) no mesmo evento de forma indolor.
        - Copiar o "look" de uma referência (still de um filme famoso, como Matrix ou Blade Runner) pro material bruto.
        - Corrigir rapidamente um clipe com white balance errado apontando para outro clipe da mesma cena que já está correto.

*   **[VideoColorGrading](https://github.com/seunghyuns98/VideoColorGrading)**
    *   **Licença:** MIT
    *   **Descrição:** Framework moderno (apresentado no ICCV) que usa modelos de difusão para alinhar atributos de cores e exportar uma LUT 3D diretamente.
    *   **Viabilidade:** **Baixa.** Pipeline de deep learning acadêmico complexo, difícil de empacotar facilmente pra um app desktop Electron. Fica apenas como estudo da tecnologia.
    *   **Situações comuns de aplicar:**
        - Quando um diretor pede para aplicar o exato mesmo grading denso e de alto contraste num comercial baseado apenas em uma imagem-referência que a agência gerou no Midjourney.
