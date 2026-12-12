<?php
/**
 * Title: Cabeçalho
 * Slug: guiaastral/cabecalho
 * Categories: header
 * Block Types: core/template-part/header
 * Inserter: no
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"div","align":"full","className":"ga-faixa-app","style":{"spacing":{"padding":{"top":"8px","bottom":"8px"}}},"backgroundColor":"dourado","textColor":"noite-media","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull ga-faixa-app has-noite-media-color has-dourado-background-color has-text-color has-background" style="padding-top:8px;padding-bottom:8px"><!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide"><!-- wp:paragraph {"className":"ga-faixa-app-texto","fontSize":"pequeno"} -->
<p class="ga-faixa-app-texto has-pequeno-font-size"><strong>Em breve: o app GuiaAstral, com seu horóscopo e seu mapa no celular.</strong> <a href="#avise-me">Quero ser avisado</a></p>
<!-- /wp:paragraph -->

<!-- wp:social-links {"iconColor":"noite-media","iconColorValue":"#141C33","size":"has-small-icon-size","className":"is-style-logos-only ga-redes","layout":{"type":"flex","flexWrap":"nowrap"}} -->
<ul class="wp-block-social-links has-small-icon-size has-icon-color is-style-logos-only ga-redes"><!-- wp:social-link {"url":"https://instagram.com/","service":"instagram"} /-->

<!-- wp:social-link {"url":"https://www.tiktok.com/","service":"tiktok"} /-->

<!-- wp:social-link {"url":"https://www.youtube.com/","service":"youtube"} /-->

<!-- wp:social-link {"url":"https://www.facebook.com/","service":"facebook"} /-->

<!-- wp:social-link {"url":"https://wa.me/","service":"whatsapp"} /--></ul>
<!-- /wp:social-links --></div>
<!-- /wp:group --></div>
<!-- /wp:group -->

<!-- wp:group {"tagName":"header","align":"full","className":"ga-cabecalho","style":{"spacing":{"padding":{"top":"12px","bottom":"12px"}}},"backgroundColor":"noite","textColor":"creme","layout":{"type":"constrained"}} -->
<header class="wp-block-group alignfull ga-cabecalho has-creme-color has-noite-background-color has-text-color has-background" style="padding-top:12px;padding-bottom:12px"><!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"nowrap","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide"><!-- wp:image {"width":"162px","linkDestination":"custom","className":"ga-logo"} -->
<figure class="wp-block-image is-resized ga-logo"><a href="/"><img src="<?php echo guiaastral_img( 'logo.png' ); ?>" alt="GuiaAstral" style="width:162px"/></a></figure>
<!-- /wp:image -->

<!-- wp:navigation {"textColor":"creme","overlayBackgroundColor":"noite","overlayTextColor":"creme","className":"ga-menu","layout":{"type":"flex","justifyContent":"center"}} -->
<!-- wp:navigation-link {"label":"Início","url":"/","kind":"custom"} /-->

<!-- wp:navigation-submenu {"label":"Soluções","url":"#solucoes","kind":"custom","className":"ga-solucoes"} -->
<!-- wp:navigation-link {"label":"Mapa Astral Completo","url":"/produto/mapa-astral-completo/","kind":"custom","description":"PDF por e-mail · R$ 89,90","className":"ga-item ga-item-mapa"} /-->

<!-- wp:navigation-link {"label":"Mapa Astral Grátis","url":"/#mapa-gratis","kind":"custom","description":"Sol, Lua e Ascendente","className":"ga-item ga-item-gratis"} /-->

<!-- wp:navigation-link {"label":"Horóscopo do Dia","url":"/horoscopo/","kind":"custom","description":"Grátis · 12 signos","className":"ga-item ga-item-horoscopo"} /-->

<!-- wp:navigation-link {"label":"Sinastria Amorosa","url":"/produto/sinastria-amorosa/","kind":"custom","description":"Para casais · R$ 69,90","className":"ga-item ga-item-sinastria"} /-->

<!-- wp:navigation-link {"label":"Revolução Solar","url":"/produto/revolucao-solar/","kind":"custom","description":"Seu novo ano · R$ 79,90","className":"ga-item ga-item-revolucao"} /-->

<!-- wp:navigation-link {"label":"Previsões do Ano","url":"/produto/previsoes-do-ano/","kind":"custom","description":"Mês a mês · R$ 79,90","className":"ga-item ga-item-previsoes"} /-->

<!-- wp:navigation-link {"label":"Mapa do Dinheiro","url":"/produto/mapa-do-dinheiro/","kind":"custom","description":"Prosperidade · R$ 79,90","className":"ga-item ga-item-dinheiro"} /-->

<!-- wp:navigation-link {"label":"Mapa da Sexualidade","url":"/produto/mapa-da-sexualidade/","kind":"custom","description":"Intimidade · 18+ · R$ 79,90","className":"ga-item ga-item-sexualidade"} /-->

<!-- wp:navigation-link {"label":"Tiragem de Tarot","url":"/produto/tiragem-de-tarot/","kind":"custom","description":"5 cartas · R$ 59,90","className":"ga-item ga-item-tarot"} /-->
<!-- /wp:navigation-submenu -->

<!-- wp:navigation-link {"label":"Blog","url":"/blog/","kind":"custom"} /-->

<!-- wp:navigation-link {"label":"Sobre","url":"/sobre/","kind":"custom"} /-->

<!-- wp:navigation-link {"label":"Contato","url":"/contato/","kind":"custom"} /-->
<!-- /wp:navigation -->

<!-- wp:shortcode -->
[guiaastral_carrinho]
<!-- /wp:shortcode --></div>
<!-- /wp:group --></header>
<!-- /wp:group -->
