# Textos de exemplo

Esta pasta mostra **o formato** dos textos de interpretação. Os textos definitivos do
GuiaAstral não ficam neste repositório público: eles ficam numa pasta do servidor,
indicada pela variável `PASTA_TEXTOS`.

Cada bloco é um arquivo `.md` (Markdown: texto simples, `**negrito**`, `*itálico*`,
linha em branco entre parágrafos). O nome do arquivo segue o padrão:

| Pasta | Exemplo de arquivo | Quando aparece |
|---|---|---|
| `introducao/` | `o-que-e-mapa-astral.md` | Em todo mapa |
| `planeta-signo/` | `lua-cancer.md` | Lua em Câncer |
| `planeta-casa/` | `venus-casa-07.md` | Vênus na casa 7 |
| `ascendente/` | `leao.md` | Ascendente em Leão |
| `aspecto/` | `sol-trigono-lua.md` | Sol em trígono com a Lua |
| `encerramento/` | `despedida.md` | Em todo mapa |

Planetas: sol, lua, mercurio, venus, marte, jupiter, saturno, urano, netuno, plutao.
Signos: aries, touro, gemeos, cancer, leao, virgem, libra, escorpiao, sagitario,
capricornio, aquario, peixes. Aspectos: conjuncao, oposicao, trigono, quadratura, sextil
(o planeta que vem antes nessa lista de planetas vem primeiro no nome).

Para ver a lista completa do que falta: `guiaastral textos --listar`.

## Horóscopo e energias do dia (`diario/`)

Os bancos de frases do horóscopo e das energias do dia ficam em `PASTA_TEXTOS/diario/`.
Cada arquivo traz **várias versões** de uma frase, **uma por parágrafo** (linha em branco
entre elas). O serviço escolhe uma versão por dia, em rodízio. Para acrescentar variedade,
basta escrever mais parágrafos no arquivo.

| Arquivo | Quando aparece |
|---|---|
| `diario/horoscopo/geral/casa-01.md` … `casa-12.md` | Panorama do dia: casa (contada a partir do signo) onde está a Lua |
| `diario/horoscopo/amor/casa-NN.md` | Amor: casa onde está Vênus |
| `diario/horoscopo/trabalho/casa-NN.md` | Trabalho: casa onde está Marte |
| `diario/horoscopo/conselho/nova.md` (`crescente`, `cheia`, `minguante`) | Conselho do dia, pela fase da Lua |
| `diario/horoscopo/destaque/temporada.md` | Quando o Sol está no signo |
| `diario/horoscopo/destaque/mercurio-retrogrado.md` | Quando Mercúrio está retrógrado |
| `diario/horoscopo/destaque/lua-nova.md`, `lua-cheia.md` | No dia exato da Lua Nova ou Cheia |
| `diario/energias/reflexoes.md` | Reflexão do dia: o parágrafo N é o do dia N do ano |
| `diario/energias/fase/nova.md` (…) | Dica da fase da Lua |
| `diario/energias/numero/1.md` … `9.md`, `11.md`, `22.md` | Número da sorte do dia |
| `diario/energias/cor/numero-1.md` … `numero-9.md` e `elemento-fogo.md` (`terra`, `ar`, `agua`) | Texto da cor da semana e do mês |

Para conferir o resultado de um dia no servidor: `guiaastral diario --data 2026-12-25 --signo leao`.

## Sinastria (`sinastria/`)

Os textos do PDF da sinastria ficam em `PASTA_TEXTOS/sinastria/`. A lista completa está em
`servico/guiaastral/sinastria.py` e o que falta aparece com `guiaastral textos --sinastria --listar`.

| Arquivo | Quando aparece |
|---|---|
| `sinastria/introducao/*.md`, `sinastria/encerramento/despedida.md` | Em toda sinastria |
| `sinastria/elementos/sol-fogo-ar.md` | Sol de um em Fogo e do outro em Ar (elementos na ordem fogo, terra, ar, agua) |
| `sinastria/elementos/lua-terra-agua.md` | O mesmo, para as Luas |
| `sinastria/lua/cancer.md`, `venus/leao.md`, `marte/aries.md` | Perfil de cada pessoa. Escreva `{nome}` onde entra o primeiro nome |
| `sinastria/aspecto/venus-marte-harmonia.md` | Vênus de um com Marte do outro, em trígono ou sextil (`conjuncao`, `harmonia` ou `tensao`) |
