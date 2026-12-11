<?php
/**
 * Title: Energias do dia
 * Slug: guiaastral/energias
 * Categories: guiaastral
 * Description: Reflexão do dia, cor da semana e do mês, número da sorte e fase da Lua.
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Energias do dia"},"align":"full","anchor":"energias","style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained"}} -->
<section id="energias" class="wp-block-group alignfull" style="padding-top:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:paragraph {"align":"center","className":"ga-sobretitulo"} -->
<p class="has-text-align-center ga-sobretitulo">Hoje no céu</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"textAlign":"center"} -->
<h2 class="wp-block-heading has-text-align-center">As energias do dia</h2>
<!-- /wp:heading -->

<!-- wp:group {"align":"wide","className":"ga-grade-energias","style":{"spacing":{"margin":{"top":"40px"},"blockGap":"20px"}},"layout":{"type":"grid","columnCount":4,"minimumColumnWidth":null}} -->
<div class="wp-block-group alignwide ga-grade-energias" style="margin-top:40px"><!-- wp:group {"className":"ga-cartao ga-reflexao ga-dupla","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao ga-reflexao ga-dupla"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Reflexão do dia</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"className":"ga-frase"} -->
<p class="ga-frase">[Frase de reflexão do dia]</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-cartao","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Cor da semana</p>
<!-- /wp:paragraph -->

<!-- wp:html -->
<span class="ga-amostra" style="background:#3E6B8A" aria-hidden="true"></span>
<!-- /wp:html -->

<!-- wp:paragraph {"className":"ga-destaque"} -->
<p class="ga-destaque">[Nome da cor]</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"fontSize":"pequeno"} -->
<p class="has-pequeno-font-size">[Por que essa cor favorece a semana]</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-cartao","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Número da sorte</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"className":"ga-numero"} -->
<p class="ga-numero">[7]</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"fontSize":"pequeno"} -->
<p class="has-pequeno-font-size">[Uma linha sobre o número de hoje]</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-cartao","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Fase da Lua</p>
<!-- /wp:paragraph -->

<!-- wp:image {"width":"64px","sizeSlug":"full","linkDestination":"none"} -->
<figure class="wp-block-image size-full is-resized"><img src="<?php echo guiaastral_img( 'lua.png' ); ?>" alt="" style="width:64px"/></figure>
<!-- /wp:image -->

<!-- wp:paragraph {"className":"ga-destaque"} -->
<p class="ga-destaque">[Lua Crescente]</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"fontSize":"pequeno"} -->
<p class="has-pequeno-font-size">[Dica para aproveitar a fase]</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-cartao","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Cor do mês</p>
<!-- /wp:paragraph -->

<!-- wp:html -->
<span class="ga-amostra" style="background:#C98A3A" aria-hidden="true"></span>
<!-- /wp:html -->

<!-- wp:paragraph {"className":"ga-destaque"} -->
<p class="ga-destaque">[Nome da cor]</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph {"fontSize":"pequeno"} -->
<p class="has-pequeno-font-size">[O tom do mês]</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-cartao ga-receba ga-dupla","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between"}} -->
<div class="wp-block-group ga-cartao ga-receba ga-dupla"><!-- wp:group {"layout":{"type":"default"}} -->
<div class="wp-block-group"><!-- wp:paragraph {"className":"ga-rotulo"} -->
<p class="ga-rotulo">Receba todo dia</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p>Horóscopo e reflexão do dia no seu e-mail ou WhatsApp, de graça.</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:buttons -->
<div class="wp-block-buttons"><!-- wp:button {"className":"ga-botao-azul"} -->
<div class="wp-block-button ga-botao-azul"><a class="wp-block-button__link wp-element-button" href="#mapa-gratis">Quero receber</a></div>
<!-- /wp:button --></div>
<!-- /wp:buttons --></div>
<!-- /wp:group --></div>
<!-- /wp:group --></section>
<!-- /wp:group -->
