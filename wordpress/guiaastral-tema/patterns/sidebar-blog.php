<?php
/**
 * Title: Barra lateral do blog
 * Slug: guiaastral/sidebar-blog
 * Categories: guiaastral
 * Inserter: no
 * Description: Busca, categorias e produtos à venda (lista do blog e páginas dos artigos).
 *
 * @package GuiaAstral
 */

$produtos = array(
	array( 'mapa-astral-completo', 'Mapa Astral Completo', 'capa.png', 'R$ 89,90' ),
	array( 'sinastria-amorosa', 'Sinastria Amorosa', 'sinastria.jpg', 'R$ 69,90' ),
	array( 'revolucao-solar', 'Revolução Solar', 'revolucao-solar.jpg', 'R$ 79,90' ),
	array( 'previsoes-do-ano', 'Previsões do Ano', 'previsoes.jpg', 'R$ 79,90' ),
	array( 'mapa-do-dinheiro', 'Mapa do Dinheiro', 'dinheiro.jpg', 'R$ 79,90' ),
	array( 'mapa-da-sexualidade', 'Mapa da Sexualidade', 'sexualidade.jpg', 'R$ 79,90' ),
	array( 'tiragem-de-tarot', 'Tiragem de Tarot', 'tarot.jpg', 'R$ 59,90' ),
);
$itens = '';
foreach ( $produtos as $p ) {
	$itens .= sprintf(
		'<a class="ga-prod-mini" href="/produto/%1$s/"><img src="%2$s" alt="" width="64" height="64" loading="lazy"><span class="ga-prod-mini-texto"><strong>%3$s</strong><span>PDF por e-mail · %4$s</span></span></a>',
		esc_attr( $p[0] ),
		guiaastral_img( $p[2] ),
		esc_html( $p[1] ),
		esc_html( $p[3] )
	);
}
?>
<!-- wp:group {"tagName":"aside","className":"ga-sidebar","layout":{"type":"default"}} -->
<aside class="wp-block-group ga-sidebar"><!-- wp:group {"className":"ga-widget","layout":{"type":"default"}} -->
<div class="wp-block-group ga-widget"><!-- wp:heading {"level":2,"className":"ga-widget-titulo"} -->
<h2 class="wp-block-heading ga-widget-titulo">Buscar</h2>
<!-- /wp:heading -->

<!-- wp:search {"label":"Buscar no blog","showLabel":false,"placeholder":"Buscar no blog…","buttonText":"Buscar","buttonUseIcon":true,"query":{"post_type":"post"}} /--></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-widget","layout":{"type":"default"}} -->
<div class="wp-block-group ga-widget"><!-- wp:heading {"level":2,"className":"ga-widget-titulo"} -->
<h2 class="wp-block-heading ga-widget-titulo">Categorias</h2>
<!-- /wp:heading -->

<!-- wp:categories {"showPostCounts":true,"className":"ga-lista-categorias"} /--></div>
<!-- /wp:group -->

<!-- wp:group {"className":"ga-widget ga-widget-produtos","layout":{"type":"default"}} -->
<div class="wp-block-group ga-widget ga-widget-produtos"><!-- wp:heading {"level":2,"className":"ga-widget-titulo"} -->
<h2 class="wp-block-heading ga-widget-titulo">Conheça nossos produtos</h2>
<!-- /wp:heading -->

<!-- wp:html -->
<?php echo $itens; // phpcs:ignore WordPress.Security.EscapeOutput ?>
<!-- /wp:html --></div>
<!-- /wp:group --></aside>
<!-- /wp:group -->
