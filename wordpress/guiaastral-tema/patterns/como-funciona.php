<?php
/**
 * Title: Como funciona
 * Slug: guiaastral/como-funciona
 * Categories: guiaastral
 * Description: Três passos: dados de nascimento, pagamento e PDF no e-mail.
 *
 * @package GuiaAstral
 */
$passos = array(
	array( 'Conte quando nasceu', 'Data, hora e cidade de nascimento. Não sabe a hora? Tudo bem, fazemos o mapa sem ela.', '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4M16 3v4M4 10h16"/>' ),
	array( 'Pague com Pix ou cartão', 'Pagamento seguro pelo Mercado Pago. Com Pix, a confirmação é na hora.', '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>' ),
	array( 'Receba o PDF no e-mail', 'Seu material chega em poucos minutos, pronto para ler no celular ou imprimir.', '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>' ),
);
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Como funciona"},"align":"full","anchor":"como-funciona","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|50"}}},"layout":{"type":"constrained"}} -->
<section id="como-funciona" class="wp-block-group alignfull" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--50)"><!-- wp:paragraph {"align":"center","className":"ga-sobretitulo"} -->
<p class="has-text-align-center ga-sobretitulo">Como funciona</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"textAlign":"center"} -->
<h2 class="wp-block-heading has-text-align-center">Três passos até o seu mapa</h2>
<!-- /wp:heading -->

<!-- wp:group {"align":"wide","className":"ga-grade-passos","style":{"spacing":{"margin":{"top":"40px"},"blockGap":"24px"}},"layout":{"type":"grid","minimumColumnWidth":"240px"}} -->
<div class="wp-block-group alignwide ga-grade-passos" style="margin-top:40px"><?php foreach ( $passos as $i => $p ) : ?><!-- wp:group {"className":"ga-cartao ga-passo","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao ga-passo"><!-- wp:html -->
<span class="ga-passo-icone" aria-hidden="true"><svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#DFB365" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><?php echo $p[2]; // phpcs:ignore WordPress.Security.EscapeOutput ?></svg></span>
<!-- /wp:html -->

<!-- wp:heading {"textAlign":"center","level":3,"fontSize":"medio","fontFamily":"texto"} -->
<h3 class="wp-block-heading has-text-align-center has-texto-font-family has-medio-font-size"><?php echo esc_html( ( $i + 1 ) . '. ' . $p[0] ); ?></h3>
<!-- /wp:heading -->

<!-- wp:paragraph {"align":"center","fontSize":"pequeno"} -->
<p class="has-text-align-center has-pequeno-font-size"><?php echo esc_html( $p[1] ); ?></p>
<!-- /wp:paragraph --></div>
<!-- /wp:group --><?php endforeach; ?></div>
<!-- /wp:group --></section>
<!-- /wp:group -->
