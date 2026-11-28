# plano.json: as cenas

Formato: uma lista com um item por bloco do `fala.md`. Cada item é uma lista de cenas `[âncora, tipo, opções]`.
- **âncora**: `null` para a 1ª cena do bloco; depois, as primeiras palavras da frase em que a cena começa, como foram faladas (acentos e maiúsculas não importam).
- Dentro das opções, tempos como `"ats"` ou `"at"` aceitam segundos desde o início da cena (`0.5`) ou palavras (`"a voz"`).
- **cores**: `t` tinta, `d` destaque, `a` alerta, `o` ok, `c` cinza, `m` marca. Maiúscula (`D`, `A`, `O`, `T`, `M`) = texto dentro de uma caixa daquela cor.
- Qualquer cena aceita `"etiqueta": "PASSO 1"` (selo no canto) e `"som": "whoosh" | "pop" | "clique" | "nenhum"`.

| tipo | para quê | opções |
|---|---|---|
| `titulo` | frase de impacto | `linhas` [[texto, cor]], `tam`, `sub` (rodapé) |
| `numero` | número que conta até o valor | `valor`, `pre`, `suf`, `rotulo`, `cor`, `sub`, `pose` |
| `pose` | personagem + frase ao lado | `pose` (nome do PNG), `linhas`, `tam` |
| `lista` | itens que entram um a um | `titulo`, `itens` [[texto, "ok" / "x" / "1"...]], `ats`, `sub` |
| `tela` | print real numa janela de navegador, com zoom e caneta | `img`, `url`, `kfs` [[quando, [cx, cy, largura]]], `marcas` [[quando, [x0, y0, x1, y1], "circulo" / "caixa" / "sublinhado", "a" / "m" / "o"]], `selo`, `at_selo`, `sub` |
| `antes_depois` | dois prints com cortina | `a`, `b`, `at`, `kfs`, `url` |
| `citacao` | regra oficial com marca-texto | `titulo`, `texto` [linhas], `marca` [índices], `at_marca`, `fonte` |
| `barras` | comparação de números | `titulo`, `itens` [[nome, valor, cor, rótulo]], `ats`, `sub` |
| `like` | pedido de like | `rotulo`, `texto`, `pose` |
| `inscricao` | botão que vira INSCRITO | `texto` (motivo + frequência), `pose` |
| `final` | espaço da tela final do YouTube | `pose` |

Coordenadas de `kfs` e `marcas` são em pixels da imagem original. `[cx, cy, largura]` = centro e largura da área mostrada; largura menor = mais zoom.

## Personagem (opcional)
Coloque PNGs com fundo transparente em `personagem/` (ex.: `padrao.png`, `feliz.png`, `apontando.png`) e o nome da pasta em `config.json > personagem`. Sem a pasta, as cenas funcionam sem personagem.

## Tema
`config.json > tema` troca as cores (`fundo`, `tinta`, `destaque`, `alerta`, `ok`, `marca`, `cinza`, `papel`), em RGB. Mude o tema em cada série para os vídeos não ficarem iguais.