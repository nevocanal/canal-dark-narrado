# canal-dark-narrado

Uma skill grátis para o **Claude Code** que faz vídeo de canal dark narrado do roteiro ao arquivo pronto: sem aparecer, sem gravar a voz e sem abrir programa de edição. É o sistema que faz os vídeos do canal [Névo](https://www.youtube.com/@nevocanal).

**O que ela faz:** pesquisa o que as pessoas buscam no YouTube, escreve o roteiro com as regras de retenção, gera a narração com IA, anima cada cena no tempo exato da palavra falada, faz as legendas, a música com volume automático, os efeitos sonoros e confere o SEO antes de você publicar.

## O que você precisa
- [Claude Code](https://claude.com/claude-code) instalado (faz parte da assinatura do Claude).
- Python 3.10 ou mais novo.
- Para a voz grátis (padrão): internet. Para clonar a sua própria voz: placa de vídeo NVIDIA.

## Como instalar
Abra o Claude Code e escreva:

> Instala esta skill para mim: https://github.com/nevocanal/canal-dark-narrado

Ou, num terminal:

```
git clone https://github.com/nevocanal/canal-dark-narrado ~/.claude/skills/canal-dark-narrado
```

Sem git: clique no botão verde **Code** > **Download ZIP** e descompacte em `~/.claude/skills/canal-dark-narrado` (no Windows, `C:\Users\SEU-USUARIO\.claude\skills\canal-dark-narrado`).

Depois, abra o Claude Code e peça: "faz um vídeo pro meu canal dark sobre ...".

## O que não vem junto (de propósito)
- Música: use só faixas que você tem licença para usar.
- Personagem: coloque os seus PNGs em `personagem/` (opcional).
- As fontes são baixadas do Google Fonts na instalação (licença OFL).

## Licença
MIT. Pode usar, mudar e compartilhar, mantendo o aviso de licença.

O formato de "skill que guia a pessoa etapa por etapa" foi inspirado em skills abertas da comunidade, como a [fluxo-de-edicao](https://github.com/LeiteZ/fluxo-de-edicao), de Lucas Leite. O código desta skill foi escrito do zero.