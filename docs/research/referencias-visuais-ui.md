# Referências Visuais de UI (Estilo Limpo / Dark Mode)

Para guiar a refatoração visual do **PowerCut** (focando em uma interface moderna de aplicativo desktop, semelhante a ferramentas para criadores), mapeamos referências que usam o estilo *"clean dark mode"* moderno. 

Estes aplicativos se destacam pelo foco na funcionalidade, uso esparso e intencional de cores e forte ênfase na tipografia e espaçamento negativo, que é exatamente o rumo que queremos para as telas de análise e wizard do nosso sistema.

## 1. Linear (Gestão de Projetos)
- **Por que serve de referência:** Considerado o "padrão ouro" do design de utilitários modernos. A UI é predominantemente composta por tons muito próximos de grafite escuro (`#1a1a1a` a `#2c2c2c`) com bordas extremamente sutis (`1px solid rgba(255, 255, 255, 0.08)`).
- **Elementos aplicáveis no PowerCut:** 
  - A hierarquia tipográfica usando variações de *font-weight* e cores de texto (ex: texto principal quase branco, textos secundários em cinza médio/escuro).
  - O estilo de botões de ação primários discretos mas visíveis (fundo semi-transparente que ganha opacidade no hover).
  - Componentes de progresso contidos e não-intrusivos.

## 2. Arc Browser (Navegador)
- **Por que serve de referência:** O Arc foca em esconder a UI até que ela seja necessária. Usa painéis de vidro translúcido, bordas arredondadas e sombras suaves, abraçando a identidade visual do SO (macOS).
- **Elementos aplicáveis no PowerCut:**
  - O tratamento de "abas" (como a navegação entre a tela inicial, wizard e organizador de mídia) feita de forma lateral ou no topo, integrada ao estilo da janela, sem parecerem botões grandes de sistema antigo.
  - Animações super curtas e satisfatórias (spring animations) para feedbacks (como o "Sincronizado" ou "Criada").

## 3. Raycast (Launcher/Ferramenta de Produtividade)
- **Por que serve de referência:** Sendo focado puramente em atalhos e listas, a interface é inteiramente voltada à eficiência. 
- **Elementos aplicáveis no PowerCut:**
  - A forma como lida com listas de opções (ex: os presets de *"Motor de Análise"* ou a lista de "*Cortes Finais*"). Ao invés de *cards* gigantescos, usar layouts compactos e densos onde você tem um atalho de teclado explícito e o foco muda rápido de um pro outro.
  - O visual do *empty state* e indicadores de "carregando" (bem textuais e diretos).

## 4. DaVinci Resolve (Inspiração Nativa)
- **Por que serve de referência:** Nosso usuário-alvo já trabalha com DaVinci Resolve. O app base (embora defasado em certos aspectos UI) tem um tom de "cinza-azulado escuro" muito específico.
- **Elementos aplicáveis no PowerCut:**
  - Não queremos imitar a interface técnica antiquada, mas precisamos manter a linguagem das cores para que o PowerCut pareça um "irmão mais novo e moderno" do Resolve. Tons azuis dessaturados ou grafites neutros. A cor principal de marca (azul) deve conversar bem com a interface nativa do NLE.

## 5. Framer (Ferramenta de Design Web)
- **Por que serve de referência:** Apresenta painéis flutuantes incrivelmente polidos e focados na interação. 
- **Elementos aplicáveis no PowerCut:**
  - O jeito como controles numéricos ou pequenos toggles (como o botão de *Sincronizar com Música*) são desenhados com tamanhos de clique (*hitboxes*) generosos mas visual minimalista.
  - Agrupamento de seções de configuração usando divisórias sutis.

## Plano de Ação sugerido (Próximos passos após a pesquisa)
- Padronizar variáveis CSS: Criar `var(--bg-primary)`, `var(--bg-secondary)`, `var(--border-subtle)` e tipografia restrita.
- Remover bordas grossas e contrastes exagerados dos `cards` no `index.html`.
- Trocar animações lineares por animações de curva *spring* (CSS `cubic-bezier`).
- Refinar os modais e alertas de status (reduzir o ruído visual de quando está aguardando o DaVinci Resolve).
