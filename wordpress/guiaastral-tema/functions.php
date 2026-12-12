<?php
/**
 * Tema GuiaAstral: funções.
 *
 * @package GuiaAstral
 */

defined( 'ABSPATH' ) || exit;

define( 'GUIAASTRAL_TEMA_VERSAO', wp_get_theme( get_template() )->get( 'Version' ) );

/**
 * Suportes do tema.
 */
function guiaastral_tema_setup() {
	add_theme_support( 'woocommerce' );
	add_theme_support( 'wc-product-gallery-zoom' );
	add_theme_support( 'wc-product-gallery-lightbox' );
	add_theme_support( 'wc-product-gallery-slider' );
	add_theme_support( 'editor-styles' );
	add_editor_style( 'assets/css/tema.css' );
}
add_action( 'after_setup_theme', 'guiaastral_tema_setup' );

/**
 * Estilos e scripts do site.
 */
function guiaastral_tema_assets() {
	wp_enqueue_style( 'guiaastral-tema', get_theme_file_uri( 'assets/css/tema.css' ), array(), GUIAASTRAL_TEMA_VERSAO );
	wp_enqueue_script( 'guiaastral-tema', get_theme_file_uri( 'assets/js/tema.js' ), array(), GUIAASTRAL_TEMA_VERSAO, array( 'in_footer' => true, 'strategy' => 'defer' ) );
	// Caminho das imagens do tema, para o CSS dos itens do menu Soluções.
	wp_add_inline_style(
		'guiaastral-tema',
		':root{--ga-img:url(' . esc_url( get_theme_file_uri( 'assets/img/' ) ) . ');}'
	);
}
add_action( 'wp_enqueue_scripts', 'guiaastral_tema_assets' );

/**
 * Categoria de padrões do tema, para achar as seções no editor.
 */
function guiaastral_tema_padroes() {
	register_block_pattern_category( 'guiaastral', array( 'label' => 'GuiaAstral' ) );
}
add_action( 'init', 'guiaastral_tema_padroes' );

/**
 * Endereço de uma imagem do tema (usado nos padrões).
 *
 * @param string $arquivo Nome do arquivo em assets/img.
 * @return string
 */
function guiaastral_img( $arquivo ) {
	return esc_url( get_theme_file_uri( 'assets/img/' . $arquivo ) );
}

/**
 * Texto "N itens" do carrinho.
 *
 * @return string
 */
function guiaastral_carrinho_texto() {
	$n = ( function_exists( 'WC' ) && WC()->cart ) ? (int) WC()->cart->get_cart_contents_count() : 0;
	return sprintf( '%d %s', $n, 1 === $n ? 'item' : 'itens' );
}

/**
 * Shortcode [guiaastral_carrinho]: botão do carrinho com a quantidade de itens.
 *
 * @return string
 */
function guiaastral_carrinho_shortcode() {
	$url = function_exists( 'wc_get_cart_url' ) ? wc_get_cart_url() : home_url( '/carrinho/' );
	$icone = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6h15l-1.5 9h-12z"/><path d="M6 6 5 3H2"/><circle cx="9" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/></svg>';
	return sprintf(
		'<a class="ga-carrinho" href="%1$s">%2$s<span class="ga-carrinho-qtd">%3$s</span><span class="screen-reader-text"> no carrinho</span></a>',
		esc_url( $url ),
		$icone,
		esc_html( guiaastral_carrinho_texto() )
	);
}
add_shortcode( 'guiaastral_carrinho', 'guiaastral_carrinho_shortcode' );

/**
 * Atualiza o "N itens" sem recarregar quando algo é adicionado ao carrinho.
 *
 * @param array $fragmentos Fragmentos do WooCommerce.
 * @return array
 */
function guiaastral_carrinho_fragmentos( $fragmentos ) {
	$fragmentos['span.ga-carrinho-qtd'] = '<span class="ga-carrinho-qtd">' . esc_html( guiaastral_carrinho_texto() ) . '</span>';
	return $fragmentos;
}
add_filter( 'woocommerce_add_to_cart_fragments', 'guiaastral_carrinho_fragmentos' );

/**
 * Carrega o script de fragmentos do WooCommerce, que o Woo deixou de carregar em todas as páginas.
 */
function guiaastral_carrinho_script() {
	if ( function_exists( 'WC' ) && ! is_cart() && ! is_checkout() ) {
		wp_enqueue_script( 'wc-cart-fragments' );
	}
}
add_action( 'wp_enqueue_scripts', 'guiaastral_carrinho_script', 20 );

/**
 * Trecho dos posts do blog um pouco mais curto.
 *
 * @return int
 */
function guiaastral_tamanho_resumo() {
	return 22;
}
add_filter( 'excerpt_length', 'guiaastral_tamanho_resumo' );

/**
 * Faz os shortcodes funcionarem dentro dos padrões do tema (cabeçalho, topo etc.).
 * O WordPress só processa shortcodes do modelo, não os que vêm de padrões.
 *
 * @param string $conteudo HTML do bloco.
 * @return string
 */
function guiaastral_shortcode_em_padroes( $conteudo ) {
	// Sem o plugin guiaastral-mapa ativo, esconde os shortcodes dele em vez de mostrar o texto cru.
	if ( false !== strpos( $conteudo, '[guiaastral_' ) && ! shortcode_exists( 'guiaastral_energias' ) ) {
		$conteudo = preg_replace( '/\[\/?guiaastral_[^\]]*\]/', '', $conteudo );
	}
	// O bloco Shortcode envolve o texto em <p>; tira o <p> em volta do shortcode sozinho na linha.
	return do_shortcode( shortcode_unautop( $conteudo ) );
}
add_filter( 'render_block_core/shortcode', 'guiaastral_shortcode_em_padroes' );

/**
 * Coloca as camadas animadas (estrelas, estrelas cadentes, roda do zodíaco, Lua e planeta)
 * nas seções escuras. Ficam fora do editor para não atrapalhar a edição.
 *
 * @param string $html  HTML do bloco.
 * @param array  $bloco Dados do bloco.
 * @return string
 */
function guiaastral_camadas_animadas( $html, $bloco ) {
	$classe = isset( $bloco['attrs']['className'] ) ? ' ' . $bloco['attrs']['className'] . ' ' : '';
	if ( false !== strpos( $classe, ' ga-heroi ' ) ) {
		$camadas = '<div class="ga-camadas" aria-hidden="true"><div class="ga-estrelas"></div><div class="ga-estrelas ga-estrelas2"></div>'
			. '<span class="ga-cadente"></span><span class="ga-cadente ga-cadente2"></span>'
			. '<div class="ga-camada ga-camada-roda" data-profundidade="-30"><img class="ga-gira" src="' . guiaastral_img( 'roda.svg' ) . '" alt="" width="760" height="760"></div>'
			. '<div class="ga-camada ga-camada-lua" data-profundidade="60"><img class="ga-flutua" src="' . guiaastral_img( 'lua.png' ) . '" alt="" width="400" height="400"></div>'
			. '<div class="ga-camada ga-camada-planeta" data-profundidade="-80"><img class="ga-flutua2" src="' . guiaastral_img( 'planeta.png' ) . '" alt="" width="170" height="170"></div></div>';
	} elseif ( false !== strpos( $classe, ' ga-faixa ' ) || false !== strpos( $classe, ' ga-secao-escura ' ) ) {
		$camadas = '<div class="ga-camadas" aria-hidden="true"><div class="ga-estrelas"></div></div>';
	} else {
		return $html;
	}
	// Logo depois da etiqueta de abertura da seção.
	return preg_replace( '/^(\s*<[a-z]+[^>]*>)/i', '$1' . $camadas, $html, 1 );
}
add_filter( 'render_block_core/group', 'guiaastral_camadas_animadas', 10, 2 );

/**
 * O WooCommerce coloca sozinho, ao lado do menu, um ícone de conta (que mostra o avatar)
 * e um mini carrinho. O tema já tem o botão "N itens", então esses dois saem.
 *
 * @param array $blocos Blocos que seriam inseridos.
 * @return array
 */
function guiaastral_sem_blocos_extras_do_woo( $blocos ) {
	return array_values( array_diff( $blocos, array( 'woocommerce/mini-cart', 'woocommerce/customer-account' ) ) );
}
add_filter( 'hooked_block_types', 'guiaastral_sem_blocos_extras_do_woo', 99 );

/**
 * Carrinho vazio em português.
 *
 * O título do carrinho vazio fica gravado no conteúdo da página Carrinho no idioma em que
 * ela foi criada ("Your cart is empty"). Aqui ele é trocado na hora de mostrar a página,
 * sem precisar editar o bloco.
 */
function guiaastral_carrinho_vazio_pt( $html ) {
	return str_replace(
		array( 'Your cart is currently empty!', 'Your cart is currently empty.', 'Your cart is empty.', 'Your cart is empty', 'New in store', 'Browse store' ),
		array( 'Seu carrinho está vazio', 'Seu carrinho está vazio.', 'Seu carrinho está vazio.', 'Seu carrinho está vazio', 'Novidades na loja', 'Ver a loja' ),
		$html
	);
}
add_filter( 'render_block_woocommerce/empty-cart-block', 'guiaastral_carrinho_vazio_pt' );
add_filter( 'render_block_woocommerce/empty-mini-cart-contents-block', 'guiaastral_carrinho_vazio_pt' );

/**
 * Páginas dos produtos: sem a aba "Avaliações" (no lugar entra a seção de depoimentos do painel).
 *
 * @param array $abas Abas da página do produto.
 * @return array
 */
function guiaastral_sem_avaliacoes( $abas ) {
	unset( $abas['reviews'] );
	return $abas;
}
add_filter( 'woocommerce_product_tabs', 'guiaastral_sem_avaliacoes', 98 );
add_filter( 'woocommerce_product_get_reviews_allowed', '__return_false' );

/**
 * "Você também vai gostar de ler": os 4 artigos aleatórios nunca incluem o artigo aberto.
 *
 * @param array    $consulta Parâmetros da consulta.
 * @param WP_Block $bloco    Bloco Query.
 * @return array
 */
function guiaastral_relacionados_sem_o_atual( $consulta, $bloco ) {
	$classe = isset( $bloco->attributes['className'] ) ? (string) $bloco->attributes['className'] : '';
	if ( false !== strpos( $classe, 'ga-aleatorios' ) && is_singular( 'post' ) ) {
		$consulta['post__not_in'] = array( get_queried_object_id() );
	}
	return $consulta;
}
add_filter( 'query_loop_block_query_vars', 'guiaastral_relacionados_sem_o_atual', 10, 2 );
