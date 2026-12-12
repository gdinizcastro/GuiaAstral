<?php
/**
 * Title: Combos
 * Slug: guiaastral/combos
 * Categories: guiaastral
 * Description: Promoção dos combos cadastrados no painel (menu Combos, plugin guiaastral-mapa). Some sozinha sem combos ativos.
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Combos"},"align":"full","anchor":"combos","className":"ga-secao-dinamica","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"}},"color":{"background":"#F3ECE0"}},"layout":{"type":"constrained"}} -->
<section id="combos" class="wp-block-group alignfull ga-secao-dinamica has-background" style="background-color:#F3ECE0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)"><!-- wp:paragraph {"align":"center","className":"ga-sobretitulo"} -->
<p class="has-text-align-center ga-sobretitulo">Promoção</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"textAlign":"center"} -->
<h2 class="wp-block-heading has-text-align-center">Combos com preço especial</h2>
<!-- /wp:heading -->

<!-- wp:group {"align":"wide","style":{"spacing":{"margin":{"top":"32px"}}},"layout":{"type":"default"}} -->
<div class="wp-block-group alignwide" style="margin-top:32px"><!-- wp:shortcode -->
[guiaastral_combos]
<!-- /wp:shortcode --></div>
<!-- /wp:group --></section>
<!-- /wp:group -->
