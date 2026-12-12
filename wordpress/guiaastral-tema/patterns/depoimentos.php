<?php
/**
 * Title: Depoimentos
 * Slug: guiaastral/depoimentos
 * Categories: guiaastral, testimonials
 * Description: Depoimentos cadastrados no painel (menu Depoimentos, plugin guiaastral-mapa).
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Depoimentos"},"align":"full","anchor":"depoimentos","className":"ga-secao-dinamica","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|50"}}},"layout":{"type":"constrained"}} -->
<section id="depoimentos" class="wp-block-group alignfull ga-secao-dinamica" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--50)"><!-- wp:paragraph {"align":"center","className":"ga-sobretitulo"} -->
<p class="has-text-align-center ga-sobretitulo">Quem já fez, conta</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"textAlign":"center"} -->
<h2 class="wp-block-heading has-text-align-center">O que nossos clientes dizem</h2>
<!-- /wp:heading -->

<!-- wp:group {"align":"wide","style":{"spacing":{"margin":{"top":"40px"}}},"layout":{"type":"default"}} -->
<div class="wp-block-group alignwide" style="margin-top:40px"><!-- wp:shortcode -->
[guiaastral_depoimentos]
<!-- /wp:shortcode --></div>
<!-- /wp:group --></section>
<!-- /wp:group -->
