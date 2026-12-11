<?php
/**
 * Title: Cabeçalho do checkout
 * Slug: guiaastral/cabecalho-checkout
 * Categories: header
 * Block Types: core/template-part/header
 * Inserter: no
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"header","align":"full","className":"ga-cabecalho","style":{"spacing":{"padding":{"top":"12px","bottom":"12px"}}},"backgroundColor":"noite","textColor":"creme","layout":{"type":"constrained"}} -->
<header class="wp-block-group alignfull ga-cabecalho has-creme-color has-noite-background-color has-text-color has-background" style="padding-top:12px;padding-bottom:12px"><!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"nowrap","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide"><!-- wp:image {"width":"150px","linkDestination":"custom","className":"ga-logo"} -->
<figure class="wp-block-image is-resized ga-logo"><a href="/"><img src="<?php echo guiaastral_img( 'logo.png' ); ?>" alt="GuiaAstral" style="width:150px"/></a></figure>
<!-- /wp:image -->

<!-- wp:paragraph {"className":"ga-compra-segura","fontSize":"pequeno"} -->
<p class="ga-compra-segura has-pequeno-font-size"><strong>Compra segura</strong> · Pix e cartão pelo Mercado Pago</p>
<!-- /wp:paragraph --></div>
<!-- /wp:group --></header>
<!-- /wp:group -->
