# Tema GuiaAstral (WordPress)

Tema de blocos em `wordpress/guiaastral-tema/`, feito para WooCommerce e para o plugin
`guiaastral-mapa` (formulário do mapa grátis e do produto).

## Instalar pelo painel

1. Gere o zip da pasta `guiaastral-tema` (ou use o zip pronto da pasta do projeto).
2. No painel: **Aparência > Temas > Adicionar novo tema > Enviar tema**, escolha o zip e clique em **Instalar agora**.
3. Antes de ativar, use **Pré-visualização ao vivo** para conferir início, produto, carrinho e checkout.
4. Clique em **Ativar**.
5. **Configurações > Leitura**: "Uma página estática", página inicial **Início** e página de posts **Blog**
   (crie as duas páginas em branco se não existirem).
6. Crie as páginas **Sobre** e **Contato**; os links do menu apontam para `/sobre/` e `/contato/`.
7. Se usar LiteSpeed Cache, limpe o cache depois de ativar.

## O que dá para editar sem código

- **Aparência > Editor > Modelos > Página inicial**: textos, botões, imagens e a ordem das seções.
- **Aparência > Editor > Padrões > GuiaAstral**: as seções prontas (topo com mapa grátis, soluções,
  energias do dia, faixa com frase, horóscopo, depoimentos, mídia, blog, chamada final, como funciona, dúvidas).
- Redes sociais: no cabeçalho ou no rodapé, clique no ícone e cole o endereço do perfil.
- Menu: clique no menu do cabeçalho; "Soluções" é um submenu. A imagem de cada item vem da classe
  `ga-item-*` (ver `assets/css/tema.css`).

## Detalhes técnicos

- Cores e fontes em `theme.json`; fontes locais em `assets/fonts` (sem Google Fonts externo).
- Efeitos: estrelas, estrelas cadentes, roda do zodíaco, Lua e planeta são colocados por
  `guiaastral_camadas_animadas()` (filtro `render_block_core/group`) nas seções com as classes
  `ga-heroi`, `ga-faixa` e `ga-secao-escura`. Parallax de rolagem por CSS (`animation-timeline: view()`)
  e de mouse por `assets/js/tema.js`. Tudo desliga com "reduzir movimento" do sistema.
- `[guiaastral_carrinho]`: botão "N itens", atualizado pelos fragmentos do WooCommerce.
- Shortcodes dentro de padrões funcionam pelo filtro `render_block_core/shortcode`.
- Blog da página inicial: bloco Consulta com paginação sem recarregar (`enhancedPagination`).

## Horóscopo e energias do dia

- A seção "As energias do dia" usa o shortcode `[guiaastral_energias]` do plugin `guiaastral-mapa` (0.4.0+).
  Sem o plugin, a seção mostra só o título.
- O menu e o rodapé levam a `/horoscopo/`; os 12 signos da página inicial levam a `/horoscopo/<signo>/`.
  Essas 13 páginas são criadas pelo plugin na primeira vez que o painel abre depois de instalar a 0.4.0.
- O conteúdo vem do serviço (`GET /diario`), muda à meia-noite de Brasília e os textos ficam em
  `PASTA_TEXTOS/diario/` no servidor (formato em `textos_exemplo/LEIA-ME.md`).
