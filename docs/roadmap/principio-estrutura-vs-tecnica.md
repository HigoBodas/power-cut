# Princípio: estrutura é estável, técnica é o parâmetro que varia

Registrado a partir da observação do usuário (2026-09-07): música e técnica de
corte são variáveis acopladas, não independentes. Cenas rápidas e
dopaminérgicas com uma música de casamento não fazem sentido; as mesmas cenas
de um casamento cortadas no ritmo de uma música de rock também não. Ou seja,
a "referência de áudio" e a "técnica de corte" têm que ser escolhidas juntas,
nunca uma ferramenta que aplica uma técnica fixa a qualquer trilha.

## Consenso de escopo

Em vez de tentar cobrir infinitos gêneros/estilos de uma vez, o ponto de
partida prático é **uma categoria por vez** — a primeira é **vídeos de
evento / after movie** (a mesma categoria do vídeo de reinauguração que
motivou o projeto originalmente).

## O que é estável vs o que varia

Dentro de uma categoria (ex: vídeo de evento), existe um padrão de
**começo-meio-fim** que se repete — tanto no vídeo final quanto na estrutura
do próprio evento sendo registrado. Esse padrão estrutural é a parte estável
e reutilizável. O que muda de um caso pro outro é a **técnica** aplicada em
cima dessa mesma estrutura: início mais rápido e agressivo vs início mais
melódico e longo, cortes secos vs cortes suaves, etc.

Implicação prática pro HypeCut: a estrutura começo-meio-fim (relacionada ao
item #14 do backlog — motor de casamento clipe-trecho) deve ser tratada como
o esqueleto fixo, e a técnica/estilo (ritmo, agressividade, tipo de
transição) como um parâmetro selecionável em cima desse esqueleto — não como
algo embutido de forma fixa no motor.

## Categorização em dois eixos (registrado 2026-09-07)

O usuário observou que categorizar só por "tipo de conteúdo" (evento,
after movie, esportivo, etc.) não é suficiente — a mesma categoria de
conteúdo pode pedir tratamentos bem diferentes dependendo da **emoção /
sentimento** que o vídeo quer passar (ex: um after movie pode ser
celebratório, nostálgico, cheio de adrenalina, romântico ou mais
institucional, e cada um desses puxa uma técnica/trilha diferente mesmo
sendo o mesmo tipo de conteúdo). Ou seja, a categorização real do HypeCut
tem dois eixos, não um:

1. **Tipo de conteúdo** — evento/after movie, (futuras categorias)
2. **Emoção/sentimento** — celebração, adrenalina/ação, nostalgia, romance,
   institucional, (outras a levantar conforme mais vídeos forem analisados)

Um template nomeado (item #17) vive no cruzamento dos dois eixos, não em só
um deles.

## Visão de longo prazo (especulativa, registrada como item #15 do backlog)

Ideia levantada: eventualmente rodar todo o processo hoje feito manualmente
entre Claude + Antigravity + DaVinci de forma autônoma, dentro da própria
ferramenta, com papéis de IA especializados (um analisa o vídeo de
referência e seleciona o trecho relevante; outro extrai as melhores cenas da
timeline do usuário pra cobrir esse trecho específico). O próprio usuário
reconhece que é especulativo ("talvez funcione, talvez não"). Não faz
sentido buildar isso antes de validar manualmente o pipeline atual com pelo
menos alguns casos reais da categoria escolhida (evento/after movie) — testar
integrado antes de automatizar teste, na ordem errada, contamina a mesma
frente que a disciplina do backlog já existe pra evitar.
