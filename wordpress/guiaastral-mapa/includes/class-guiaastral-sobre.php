<?php
/**
 * Página "Sobre": criada uma vez como RASCUNHO, com a foto (assets/sobre.jpg) e um texto
 * provisório. O dono do site troca o texto no editor de páginas e publica.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Sobre {

	const OPCAO = 'guiaastral_pagina_sobre';

	public static function iniciar() {
		add_action( 'admin_init', array( __CLASS__, 'criar_pagina' ) );
	}

	public static function criar_pagina() {
		if ( get_option( self::OPCAO ) || ! current_user_can( 'publish_pages' ) ) {
			return;
		}
		update_option( self::OPCAO, 1 );
		if ( get_page_by_path( 'sobre' ) ) {
			return;
		}
		$foto = esc_url( GUIAASTRAL_URL . 'assets/sobre.jpg' );
		$html = <<<HTML
<!-- wp:media-text {"mediaPosition":"left","mediaType":"image","mediaWidth":38,"verticalAlignment":"center","imageFill":false} -->
<div class="wp-block-media-text alignwide is-stacked-on-mobile is-vertically-aligned-center" style="grid-template-columns:38% auto"><figure class="wp-block-media-text__media"><img src="{$foto}" alt="Foto da astróloga do GuiaAstral" style="border-radius:12px"/></figure><div class="wp-block-media-text__content"><!-- wp:heading {"level":2} -->
<h2 class="wp-block-heading">Sobre o GuiaAstral</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>O GuiaAstral nasceu para tornar a astrologia simples, acolhedora e acessível a quem tem curiosidade sobre si mesmo. Aqui você encontra mapas e leituras escritos em linguagem clara, sem jargão, para ler com calma e guardar.</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p>(Texto provisório: substitua esta página pelo texto da sua história no editor de páginas e publique.)</p>
<!-- /wp:paragraph --></div></div>
<!-- /wp:media-text -->
HTML;
		wp_insert_post(
			array(
				'post_type'    => 'page',
				'post_status'  => 'draft',
				'post_title'   => 'Sobre',
				'post_name'    => 'sobre',
				'post_content' => $html,
			)
		);
	}
}
