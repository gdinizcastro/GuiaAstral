=== GuiaAstral – Mapa Astral ===
Requires at least: 6.4
Requires PHP: 8.0
Stable tag: 0.16.0
License: AGPL-3.0-or-later

Pede os dados de nascimento na página do produto e envia os pedidos pagos ao serviço de mapas do GuiaAstral.

== Instalação ==

1. Em Plugins > Adicionar novo > Enviar plugin, envie o arquivo guiaastral-mapa.zip e ative.
2. Em WooCommerce > GuiaAstral, informe o endereço do serviço e o segredo (o mesmo SEGREDO_WEBHOOK do servidor).
3. Clique em "Testar conexão com o serviço".
4. Crie um produto virtual e marque-o em "Produtos de mapa astral", na mesma página de configurações.

== O que o plugin faz ==

* Formulário de nascimento na página do produto: nome, data, hora (ou "não sei a hora"), cidade com sugestões e autorização de uso dos dados.
* Os dados aparecem no carrinho, no checkout, nos emails e no pedido.
* Pedido pago (Processando ou Concluído): envia ao serviço, que gera o PDF e manda por email.
* Se o serviço estiver fora do ar, tenta de novo sozinho (2, 10, 30, 120 e 360 minutos) e depois avisa o email do administrador.
* No pedido: ações "Reenviar mapa astral" e "Consultar estado do mapa astral".
* Em Minha conta > Pedidos: botão "Baixar o mapa astral (PDF)".
* Sinastria: marque um produto em "Produtos de sinastria" (WooCommerce > GuiaAstral). A página do produto passa a pedir os dados de duas pessoas, e o serviço gera e envia o PDF da sinastria amorosa (os dois mapas, afinidade por área, como cada um ama e os encontros entre os planetas).
* Revolução Solar (0.6.0): marque um produto em "Produtos de revolução solar". A página do produto pede os dados de nascimento (hora obrigatória), o ano do aniversário e a cidade onde a pessoa vai estar no aniversário (se não souber, a cidade onde mora). O serviço calcula o momento exato em que o Sol volta ao grau do nascimento e envia o PDF do ano (ascendente do ano, áreas em destaque, Sol, Lua e planetas nas casas).
* Previsões do Ano (0.7.0): marque um produto em "Produtos de previsões do ano". A página do produto pede os dados de nascimento (hora opcional) e o ano (este ou o próximo; a partir de outubro o próximo vem marcado). O serviço calcula os trânsitos de Júpiter, Saturno, Urano, Netuno e Plutão sobre o mapa natal, de janeiro a dezembro, e envia o PDF com linha do tempo, grandes temas, casas de Júpiter e Saturno, fases do ano com datas de pico e resumo mês a mês.
* Mapa grátis: o shortcode [guiaastral_mapa_gratis] mostra um formulário que pede nome, nascimento e email ou WhatsApp, e devolve na hora um resumo (Sol, Lua e Ascendente, com a roda do mapa) e um convite para comprar o mapa completo. O contato vai para a lista da Brevo configurada no servidor (BREVO_LISTA_LEADS), e quem informou email recebe o resumo por email. Limite: 5 mapas grátis por hora por visitante.
* Página de resultado: crie uma página com o shortcode [guiaastral_mapa_gratis_resultado] (de preferência com o modelo "Página larga"). O formulário passa a levar o visitante para ela, que mostra a roda grande, o resumo e o convite para o mapa completo. Sem essa página, o resultado aparece no lugar do formulário.
* Mapa do Dinheiro (0.10.0): marque um produto em "Produtos de mapa do dinheiro". A página do produto pede os dados de nascimento com hora obrigatória. O serviço lê as casas 2, 6, 8 e 10, o regente da casa 2, Vênus, Júpiter, Saturno e a Parte da Fortuna e envia o PDF com perfil, caminhos de prosperidade e textos de cada ponto, com aviso de que não é aconselhamento financeiro.
* Mapa da Sexualidade (0.13.0): marque um produto em "Produtos de mapa da sexualidade". É um conteúdo 18+: a página do produto mostra um aviso, pede os dados de nascimento com hora obrigatória e uma confirmação de maioridade, e recusa datas de nascimento de menores de 18 anos. O serviço lê Vênus, Marte, Lua, Plutão, Lua Negra e as casas 5, 7, 8 e 12 e envia o PDF com perfil, ingredientes da intimidade e textos de cada ponto, sem conteúdo explícito.
* Tiragem de Tarot (0.13.0): marque um produto em "Produtos de tiragem de tarot". A página do produto pede só nome, tema (geral, amor, trabalho e dinheiro ou crescimento) e uma pergunta opcional, sem dados de nascimento. O serviço sorteia 5 cartas do baralho original do GuiaAstral (78 cartas) e envia o PDF com a leitura de cada posição e síntese final.
* Combos (0.13.0): menu "Combos" no painel. Cada combo tem nome, produtos e preço do conjunto. Quando todos os produtos estão no carrinho, o desconto é aplicado sozinho (linha "Combo: ..." nos totais) e cada produto continua no pedido, então cada PDF é gerado. Avisos "adicione X e pague menos" na página dos produtos e no carrinho, e a vitrine [guiaastral_combos] para a página inicial (o tema 1.0.14 já a mostra depois de "Nossas soluções"). Na primeira abertura do painel após os produtos estarem marcados, cria "Mapa Astral + Sinastria" e "Mapa do Dinheiro + Mapa da Sexualidade" a R$ 139,90.
* Combo em etapas (0.15.1): como cada produto pede os dados na própria página, o botão "Quero o combo" abre o primeiro produto com o combo marcado; ao adicionar, o cliente é levado ao próximo produto do combo e, no fim, ao carrinho, onde o desconto aparece.
* Horóscopo do dia: ao abrir o painel pela primeira vez depois de instalar a versão 0.4.0, o plugin cria a página /horoscopo/ (os 12 signos com o resumo do dia) e as 12 páginas /horoscopo/aries/, /horoscopo/touro/ etc., com a previsão completa de cada signo (panorama, amor, trabalho, conselho, número da sorte, cor do dia e fase da Lua). O conteúdo vem do serviço (rota /diario) e muda sozinho à meia-noite de Brasília. Shortcodes: [guiaastral_horoscopo] e [guiaastral_horoscopo signo="aries"].
* Energias do dia: o shortcode [guiaastral_energias] mostra reflexão do dia, cor da semana, número da sorte, fase da Lua (desenhada como é vista no Brasil) e cor do mês. O tema GuiaAstral 1.0.3 já usa esse shortcode na página inicial.
* Com o LiteSpeed Cache, as páginas que mostram o horóscopo ou as energias ficam guardadas no máximo até a meia-noite.
* Depoimentos e logos de mídia (0.8.0): no menu do painel aparecem "Depoimentos" e "Destaque na mídia". Os depoimentos aparecem em "O que nossos clientes dizem" ([guiaastral_depoimentos]) e os logos em "Fomos destaque na mídia" ([guiaastral_midia]); sem nenhum item cadastrado, a seção some. Na primeira abertura do painel, o plugin cria 4 depoimentos fictícios marcados como EXEMPLO, para excluir depois.
* Página Contato (0.8.0): [guiaastral_contato] mostra o formulário e envia as mensagens para contato@guiaastral.shop (wp_mail), com campo-armadilha, tempo mínimo e limite de 3 envios por hora por visitante. O plugin cria a página /contato/ sozinho se ela não existir.
* Comentários do blog (0.9.0): ao abrir o painel pela primeira vez, o plugin liga a moderação (todo comentário espera a sua aprovação), limita a 1 link, avisa por email, fecha pingbacks, reabre comentários nos artigos e cria a página /blog/ se não existir. Comentários só em artigos. Proteção: campo-armadilha, tempo mínimo de 4 segundos e limite de 3 comentários por 10 minutos por visitante.
* Receba todo dia (0.14.0): o shortcode [guiaastral_receba] (página /receba-todo-dia/, criada sozinha) pede nome, e-mail e signo, com autorização. O serviço manda um e-mail de boas-vindas com o horóscopo de hoje e, depois, o horóscopo do signo todo dia a partir das 7h de Brasília. Cada e-mail tem link para cancelar com um clique. O card "Receba todo dia" da página inicial aponta para essa página.
* Lista da Brevo para clientes (0.14.0): todo pedido pago (Processando ou Concluído), de qualquer produto, coloca o e-mail do cliente na lista da Brevo configurada no servidor (BREVO_LISTA_CLIENTES, padrão 3 = "Segunda Compra"), sem duplicar. Se falhar, tenta de novo sozinho e o pedido não é afetado. O checkout avisa que o e-mail recebe novidades.
* 0.13.1: os combos iniciais também são criados quando os produtos ainda não foram marcados em WooCommerce > GuiaAstral (o plugin procura pelos endereços mapa-astral-completo, sinastria-amorosa, mapa-do-dinheiro e mapa-da-sexualidade).
* 0.15.0: nova aparência do Receba todo dia (painel escuro, cartão, signos para escolher com um toque) e menu WooCommerce > Receba todo dia, com o botão "Enviar e-mail de teste".
* 0.15.1: combos em etapas: "Quero o combo" abre o primeiro produto e, ao adicionar, leva ao próximo produto do combo e depois ao carrinho.
* 0.16.0: app GuiaAstral (PWA e app Android da Play Store): manifest, service worker, página /app/ (horóscopo do signo escolhido, energias, mapa grátis, leituras, blog), modo app (sem Mapa da Sexualidade; produtos em vitrine, sem compra), notificações push (horóscopo às 7h e avisos manuais em WooCommerce > App e notificações) e /.well-known/assetlinks.json.
* 0.14.1: o desconto dos combos agora baixa o preço de cada produto no carrinho (aparece na linha do produto, com o preço normal riscado, no carrinho em blocos, no checkout e no pedido), em vez de uma linha "Combo: ..." nos totais. Também vale para outro produto marcado no mesmo tipo (mesma lista em WooCommerce > GuiaAstral).
