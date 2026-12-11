=== GuiaAstral – Mapa Astral ===
Requires at least: 6.4
Requires PHP: 8.0
Stable tag: 0.3.0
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
* Mapa grátis: o shortcode [guiaastral_mapa_gratis] mostra um formulário que pede nome, nascimento e email ou WhatsApp, e devolve na hora um resumo (Sol, Lua e Ascendente, com a roda do mapa) e um convite para comprar o mapa completo. O contato vai para a lista da Brevo configurada no servidor (BREVO_LISTA_LEADS), e quem informou email recebe o resumo por email. Limite: 5 mapas grátis por hora por visitante.
* Página de resultado: crie uma página com o shortcode [guiaastral_mapa_gratis_resultado] (de preferência com o modelo "Página larga"). O formulário passa a levar o visitante para ela, que mostra a roda grande, o resumo e o convite para o mapa completo. Sem essa página, o resultado aparece no lugar do formulário.
