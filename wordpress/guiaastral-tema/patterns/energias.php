<?php
/**
 * Title: Energias do dia
 * Slug: guiaastral/energias
 * Categories: guiaastral
 * Description: Reflexão do dia, cor da semana e do mês, número da sorte e fase da Lua (atualizados sozinhos todo dia pelo plugin guiaastral-mapa).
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

<!-- wp:shortcode -->
[guiaastral_energias]
<!-- /wp:shortcode --></section>
<!-- /wp:group -->
