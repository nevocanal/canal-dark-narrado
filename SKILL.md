---
name: canal-dark-narrado
description: Faz vídeos de canal dark narrado (sem aparecer e sem gravar a voz) do roteiro ao vídeo pronto, dentro do Claude Code - pesquisa de busca, roteiro com retenção, narração com IA (grátis ou com a sua voz clonada), animação sincronizada com cada palavra, legendas, música com ducking e SEO conferido. Use quando a pessoa disser "faz um vídeo pro meu canal dark", "instala essa skill", "monta o vídeo", "narra esse roteiro", ou pedir para continuar um vídeo desta skill.
---

# Canal dark narrado

Você faz o vídeo inteiro. A pessoa dá a ideia, aprova o roteiro e revisa a prévia. Os scripts da pasta `scripts/` fazem a parte pesada (voz, transcrição, desenho dos quadros, som e render).

Fale em português simples, uma etapa por vez, com a sua sugestão já dita. A pessoa pode não saber programar: explique o que está acontecendo em uma frase.

## Como rodar
Sempre o mesmo comando, de dentro da pasta da skill:
- Windows: `python "<pasta da skill>\scripts\canal.py" COMANDO`
- Mac/Linux: `python3 "<pasta da skill>/scripts/canal.py" COMANDO`

O ambiente fica em `~/canal-dark-narrado` (ou na pasta da variável `CANAL_DARK_HOME`, útil se o disco C: estiver cheio).

## Etapa 0 - Instalar (uma vez)
1. Confira se há Python 3.10 ou mais novo. Se não houver, mande a pessoa instalar em python.org (no Windows, marcar "Add to PATH").
2. Rode `canal.py instalar`. Para clonar a voz da própria pessoa com placa NVIDIA, `canal.py instalar --omnivoice` (bem maior).
3. Explique os dois motores de voz: **edge** (padrão, grátis, precisa de internet, sem placa de vídeo, voz neutra) e **omnivoice** (local, clona a voz dela a partir de 10 a 20 s gravados).

## Etapa 1 - Tema e SEO, antes do roteiro
Leia `guias/seo.md`. Rode `canal.py busca sug "tema"` e `canal.py busca top "frase"`. Proponha 1 frase principal que as pessoas digitam e 3 opções de título. **A pessoa escolhe.**

## Etapa 2 - Roteiro
Leia `guias/roteiro.md`. Crie o projeto com `canal.py novo PASTA` e escreva o `fala.md`: blocos de 1 a 4 frases separados por uma linha em branco, texto de conversa, números escritos como números. Mostre e **espere a aprovação**.

## Etapa 3 - Voz
Ajuste `config.json` (motor, voz, velocidade). Rode `canal.py voz PASTA`. Leia a conferência: bloco abaixo de 0,80 precisa ser ouvido. Para refazer, `canal.py voz PASTA 3 7` (refaz só os blocos 3 e 7). Peça para a pessoa ouvir `audio/voz.wav` antes de seguir.

## Etapa 4 - Plano de cenas
Leia `guias/plano.md`. Escreva o `plano.json`: uma lista de cenas por bloco do `fala.md`, cada cena presa a uma palavra da narração. Prints e imagens vão em `imagens/`. Regras:
- imagem muda a cada 2 a 4 s nos primeiros 30 s, e nunca fica mais de 10 s parada;
- o que o título e a capa prometem aparece nos 3 primeiros segundos;
- tela real (print, página, painel) sempre que o assunto permitir; texto animado é o tempero, não o prato;
- só use imagens que a pessoa tem direito de usar; borre rostos e dados de terceiros.

## Etapa 5 - Revisão antes do render
Rode `canal.py quadros PASTA` e abra `revisao/folha.jpg` (1 quadro de cada cena). Procure texto cortado, cena repetida, imagem errada. Corrija o plano e repita. Mostre a folha para a pessoa.

## Etapa 6 - Render
`canal.py render PASTA` gera o vídeo final (1080p, 30 fps, som perto de -14 LUFS, o volume que o YouTube usa) e o `legendas.srt`. Música é opcional: só faixas que a pessoa tem licença de usar, listadas em `config.json > musica`. Os efeitos sonoros são gerados pelo próprio script.

## Etapa 7 - Publicação
Preencha `publicacao.md` (título, descrição, capítulos dos tempos reais, tags) e rode `canal.py seo PASTA "frase principal"` até tudo dar OK. Entregue a lista: vídeo, legendas, título, descrição, tags, capa, tela final (últimos 6 s ficam livres para ela) e horário.

## Regras que valem sempre
- Honestidade: não prometa resultado, não invente número, diga a data dos dados. Print reconstruído é rotulado como reconstrução.
- Antes de instalar, apagar ou publicar algo, diga o que vai fazer e espere o "sim". Você não publica nada no YouTube.
- Anote em `aprendizados.md`, na pasta do projeto, o que deu errado e como resolveu: isso vira regra no próximo vídeo.