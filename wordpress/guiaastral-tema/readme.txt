=== GuiaAstral ===
Requires at least: 6.5
Tested up to: 6.9
Requires PHP: 7.4
License: GPLv2 or later

Tema de blocos do GuiaAstral, feito para WooCommerce.

== Seções da página inicial ==
Cada seção é um padrão (Aparência > Editor > Padrões > GuiaAstral):
topo com o mapa grátis, nossas soluções, energias do dia, faixa com frase,
horóscopo do dia, depoimentos, fomos destaque na mídia, últimas publicações
e chamada final. Também há "Como funciona" e "Dúvidas frequentes", usados na
página do produto.

== Shortcodes ==
[guiaastral_carrinho] botão do carrinho com "N itens".
O formulário do mapa grátis vem do plugin GuiaAstral – Mapa Astral:
[guiaastral_mapa_gratis].
As energias do dia (reflexão, cores, número da sorte e fase da Lua) vêm do mesmo plugin
(versão 0.4.0 ou mais nova): [guiaastral_energias]. O menu "Horóscopo do Dia" leva a /horoscopo/,
página que o plugin cria sozinho com os 12 signos.

== Créditos ==
Fontes Cormorant Garamond e Nunito Sans: SIL Open Font License 1.1.
Imagens (céu, Lua, planeta, capas): criadas para o GuiaAstral.

== 1.0.8 ==
Depoimentos e logos de mídia agora vêm do painel (plugin 0.8.0, menus "Depoimentos" e "Destaque na mídia"). Banner do mapa grátis nas páginas do blog (padrão guiaastral/banner-mapa-gratis). Modelo da página Contato (page-contato.html, usa [guiaastral_contato]). "Como funciona" ocupa toda a largura.

== 1.0.9 ==
Páginas dos produtos sem a aba Avaliações (entra a seção "O que nossos clientes dizem"). Paginação do blog sem recarregar a página (tema.js). Menu com a mesma cor em todos os itens. Página Blog (modelo page-blog.html e home.html) com barra lateral (busca, categorias e produtos à venda), a mesma barra nos artigos, na busca e nas categorias; comentários nos artigos (precisa do plugin 0.9.0 para a proteção contra spam); sem "Artigo anterior / Próximo artigo"; seção "Você também vai gostar de ler" com 4 artigos aleatórios.

== 1.0.10 ==
Subtítulos de Revolução Solar e Previsões do Ano no menu Soluções agora têm a mesma cor cinza dos outros itens.

== 1.0.11 ==
Mapa do Dinheiro disponível (R$ 79,90): card em "Nossas soluções", item no menu Soluções, link no rodapé e na barra lateral do blog, todos para /produto/mapa-do-dinheiro/ (precisa do plugin 0.10.0).

== 1.0.12 ==
Mapa da Sexualidade disponível (R$ 79,90, conteúdo 18+): card em "Nossas soluções", item no menu Soluções, link no rodapé e na barra lateral do blog, todos para /produto/mapa-da-sexualidade/ (precisa do plugin 0.11.0). Grade de produtos com 6 cards em duas linhas de 3.

== 1.0.13 ==
Tiragem de Tarot disponível (R$ 59,90): card em "Nossas soluções", item no menu Soluções, link no rodapé e na barra lateral do blog, todos para /produto/tiragem-de-tarot/ (precisa do plugin 0.12.0). Imagem tarot.jpg. Com 7 produtos, o último card fica centralizado na terceira linha.

== 1.0.15 ==
Seção "Combos com preço especial" na página inicial, logo depois de "Nossas soluções" (padrão guiaastral/combos, shortcode [guiaastral_combos] do plugin 0.13.0). Some sozinha se não houver combos ativos.
Mensagem "adicionado ao carrinho" com botão verde "Finalizar compra" (vai ao checkout). Produtos da home em carrossel automático (setas, pontos, pausa ao passar o mouse/tocar). Checkout sem "Adicionar uma nota ao pedido" e com preenchimento de rua, cidade e estado pelo CEP (ViaCEP, assets/js/cep.js). Links das redes sociais editáveis em Aparência > Redes sociais (shortcode [guiaastral_redes]).

== 1.0.16 ==
Página "Sobre" (/sobre/): modelo page-sobre.html e padrão guiaastral/sobre com a foto da Letícia (assets/img/leticia.jpg), texto de apresentação e banner do mapa grátis no final. A página é criada sozinha como RASCUNHO (ao abrir o painel); publique depois de conferir os dados biográficos. O texto pode ser editado em Aparência > Editor > Padrões > Sobre.

Botão "Finalizar compra" bem destacado (verde escuro, letra branca, à direita da caixa) com CSS reforçado para vencer o estilo do WooCommerce. A seção de combos é inserida sozinha depois de "Nossas soluções" quando a página inicial foi salva no Editor sem ela.

== 1.0.17 ==
Checkout: o campo CEP vem logo depois do sobrenome, antes de País, e País ganhou espaço acima. (Checkout em blocos: CSS; clássico: prioridade dos campos.)

== 1.0.18 ==
Loja, categoria de produto e busca de produtos: título e "Início / Loja" não aparecem mais duplicados (ficam só os do WooCommerce). Seletor "Ordenação padrão" com o estilo dos demais campos do site.
