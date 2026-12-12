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


/**
 * Mensagem "adicionado ao carrinho": o botão "Ver carrinho" vira "Finalizar compra"
 * (verde escuro, texto branco) e leva direto ao checkout.
 *
 * @param string $mensagem Mensagem do WooCommerce.
 * @return string
 */
function guiaastral_mensagem_carrinho( $mensagem ) {
	if ( ! function_exists( 'wc_get_checkout_url' ) ) {
		return $mensagem;
	}
	$botao = '<a href="' . esc_url( wc_get_checkout_url() ) . '" class="button wc-forward ga-finalizar">Finalizar compra</a>';
	$novo  = preg_replace( '#<a [^>]*class="[^"]*wc-forward[^"]*"[^>]*>.*?</a>#s', $botao, $mensagem, 1, $n );
	return $n ? $novo : $mensagem;
}
add_filter( 'wc_add_to_cart_message_html', 'guiaastral_mensagem_carrinho', 20 );

/**
 * Checkout sem o campo "Adicionar uma nota ao pedido" (versão clássica e em blocos).
 */
add_filter( 'woocommerce_enable_order_notes_field', '__return_false' );

function guiaastral_sem_nota_do_pedido( $html, $bloco ) {
	return 'woocommerce/checkout-order-note-block' === $bloco['blockName'] ? '' : $html;
}
add_filter( 'render_block', 'guiaastral_sem_nota_do_pedido', 10, 2 );

/**
 * Autopreenchimento do endereço pelo CEP (ViaCEP) no checkout.
 */
function guiaastral_cep_script() {
	if ( function_exists( 'is_checkout' ) && is_checkout() ) {
		wp_enqueue_script( 'guiaastral-cep', get_theme_file_uri( 'assets/js/cep.js' ), array(), GUIAASTRAL_TEMA_VERSAO, array( 'in_footer' => true, 'strategy' => 'defer' ) );
	}
}
add_action( 'wp_enqueue_scripts', 'guiaastral_cep_script' );

/**
 * Redes sociais: links editáveis em Aparência > Redes sociais.
 *
 * @return array Rótulos por rede.
 */
function guiaastral_redes_lista() {
	return array(
		'instagram' => 'Instagram (endereço do perfil)',
		'tiktok'    => 'TikTok (endereço do perfil)',
		'youtube'   => 'YouTube (endereço do canal)',
		'facebook'  => 'Facebook (endereço da página)',
		'whatsapp'  => 'WhatsApp (número com DDD, só números)',
	);
}

function guiaastral_redes_menu() {
	add_theme_page( 'Redes sociais', 'Redes sociais', 'manage_options', 'guiaastral-redes', 'guiaastral_redes_pagina' );
}
add_action( 'admin_menu', 'guiaastral_redes_menu' );

function guiaastral_redes_pagina() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	if ( isset( $_POST['guiaastral_redes_nonce'] ) && wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['guiaastral_redes_nonce'] ) ), 'guiaastral_redes' ) ) {
		$novo = array();
		foreach ( array_keys( guiaastral_redes_lista() ) as $rede ) {
			$valor = isset( $_POST['redes'][ $rede ] ) ? trim( sanitize_text_field( wp_unslash( $_POST['redes'][ $rede ] ) ) ) : '';
			$novo[ $rede ] = 'whatsapp' === $rede ? preg_replace( '/\D+/', '', $valor ) : ( '' === $valor ? '' : esc_url_raw( $valor ) );
		}
		update_option( 'guiaastral_redes', $novo );
		echo '<div class="notice notice-success"><p>Redes sociais salvas.</p></div>';
	}
	$atual = (array) get_option( 'guiaastral_redes', array() );
	echo '<div class="wrap"><h1>Redes sociais</h1><p>Cole o endereço completo (começando com https://). Deixe em branco para esconder o ícone. Os ícones aparecem na faixa do topo e no rodapé.</p><form method="post">';
	wp_nonce_field( 'guiaastral_redes', 'guiaastral_redes_nonce' );
	echo '<table class="form-table">';
	foreach ( guiaastral_redes_lista() as $rede => $rotulo ) {
		printf(
			'<tr><th><label for="r-%1$s">%2$s</label></th><td><input type="text" class="regular-text" id="r-%1$s" name="redes[%1$s]" value="%3$s" placeholder="%4$s"></td></tr>',
			esc_attr( $rede ),
			esc_html( $rotulo ),
			esc_attr( isset( $atual[ $rede ] ) ? $atual[ $rede ] : '' ),
			'whatsapp' === $rede ? '5511999999999' : 'https://'
		);
	}
	echo '</table>';
	submit_button( 'Salvar' );
	echo '</form></div>';
}

/**
 * Shortcode [guiaastral_redes]: ícones das redes sociais com os links do painel.
 *
 * @return string
 */
function guiaastral_redes_shortcode( $atts = array() ) {
	$atts = shortcode_atts( array( 'rodape' => '' ), $atts );
	$icones = array(
		'instagram' => '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r="1" fill="currentColor" stroke="none"/></svg>',
		'tiktok'    => '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M16.6 5.82A4.28 4.28 0 0 1 15.54 3h-3.09v12.4a2.59 2.59 0 0 1-2.59 2.5c-1.42 0-2.6-1.16-2.6-2.6 0-1.72 1.66-3.01 3.37-2.48V9.66c-3.45-.46-6.47 2.22-6.47 5.64 0 3.33 2.76 5.7 5.69 5.7 3.14 0 5.69-2.55 5.69-5.7V9.01a7.35 7.35 0 0 0 4.3 1.38V7.3s-1.88.09-3.24-1.48z"/></svg>',
		'youtube'   => '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="M10 9.2v5.6l5-2.8z" fill="currentColor" stroke="none"/></svg>',
		'facebook'  => '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12c0 5 3.7 9.1 8.4 9.9v-7H7.9V12h2.5V9.8c0-2.5 1.5-3.9 3.8-3.9 1.1 0 2.2.2 2.2.2v2.5h-1.3c-1.2 0-1.6.8-1.6 1.6V12h2.8l-.4 2.9h-2.3v7C18.3 21.1 22 17 22 12c0-5.5-4.5-10-10-10z"/></svg>',
		'whatsapp'  => '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M3 21l1.65-4.9A8.5 8.5 0 1 1 8 19.4z"/><path d="M9 8.5c0 3.5 2.5 6.5 6.5 6.5l.8-1.7-1.9-1-.9.8c-.8-.4-1.6-1.2-2-2l.8-.9-1-1.9z" fill="currentColor" stroke="none"/></svg>',
	);
	$nomes = array( 'instagram' => 'Instagram', 'tiktok' => 'TikTok', 'youtube' => 'YouTube', 'facebook' => 'Facebook', 'whatsapp' => 'WhatsApp' );
	$dados = (array) get_option( 'guiaastral_redes', array() );
	$itens = '';
	foreach ( $icones as $rede => $svg ) {
		$valor = isset( $dados[ $rede ] ) ? $dados[ $rede ] : '';
		if ( '' === $valor ) {
			continue;
		}
		$url   = 'whatsapp' === $rede ? 'https://wa.me/' . $valor : $valor;
		$itens .= '<li class="wp-social-link"><a href="' . esc_url( $url ) . '" target="_blank" rel="noopener noreferrer" aria-label="' . esc_attr( $nomes[ $rede ] ) . '">' . $svg . '</a></li>';
	}
	return '' === $itens ? '' : '<ul class="ga-redes' . ( $atts['rodape'] ? ' ga-redes-rodape' : '' ) . '">' . $itens . '</ul>';
}
add_shortcode( 'guiaastral_redes', 'guiaastral_redes_shortcode' );

/**
 * Cria a página /sobre/ uma vez, como RASCUNHO (o conteúdo vem do modelo page-sobre).
 * Ela fica em rascunho até a Letícia/Gustavo conferirem os dados biográficos.
 */
function guiaastral_criar_pagina_sobre() {
	if ( get_option( 'guiaastral_pagina_sobre' ) || ! current_user_can( 'manage_options' ) ) {
		return;
	}
	update_option( 'guiaastral_pagina_sobre', 1 );
	if ( get_page_by_path( 'sobre' ) ) {
		return;
	}
	wp_insert_post(
		array(
			'post_title'  => 'Sobre',
			'post_name'   => 'sobre',
			'post_type'   => 'page',
			'post_status' => 'draft',
		)
	);
}
add_action( 'admin_init', 'guiaastral_criar_pagina_sobre' );

/**
 * Descrição para buscadores na página Sobre.
 */
function guiaastral_sobre_descricao() {
	if ( is_page( 'sobre' ) ) {
		echo '<meta name="description" content="' . esc_attr( 'Conheça Letícia Mística e o propósito do Guia Astral: astrologia com clareza, profundidade e linguagem acessível.' ) . '">' . "\n";
	}
}
add_action( 'wp_head', 'guiaastral_sobre_descricao', 5 );

/**
 * Título da aba na página Sobre.
 */
function guiaastral_sobre_titulo( $titulo ) {
	if ( is_page( 'sobre' ) ) {
		$titulo['title'] = 'Sobre Letícia Mística';
	}
	return $titulo;
}
add_filter( 'document_title_parts', 'guiaastral_sobre_titulo' );

/**
 * Garante a seção de combos na home mesmo quando o modelo da página inicial foi salvo
 * no Editor do Site sem ela: logo depois de "Nossas soluções" ela é inserida, a não ser que
 * o modelo ou a página já tragam o padrão de combos.
 *
 * @param string $html  HTML do bloco.
 * @param array  $bloco Dados do bloco.
 * @return string
 */
function guiaastral_combos_na_home( $html, $bloco ) {
	static $feito = false;
	if ( $feito || empty( $bloco['attrs']['anchor'] ) || 'solucoes' !== $bloco['attrs']['anchor'] || ! shortcode_exists( 'guiaastral_combos' ) ) {
		return $html;
	}
	global $_wp_current_template_content;
	$fontes = (string) $_wp_current_template_content . ( is_singular() ? (string) get_post_field( 'post_content', get_queried_object_id() ) : '' );
	if ( false !== strpos( $fontes, 'guiaastral/combos' ) || false !== strpos( $fontes, 'id="combos"' ) || false !== strpos( $fontes, 'guiaastral_combos' ) ) {
		return $html;
	}
	$feito = true;
	return $html . do_blocks( '<!-- wp:pattern {"slug":"guiaastral/combos"} /-->' );
}
add_filter( 'render_block_core/group', 'guiaastral_combos_na_home', 20, 2 );


/**
 * Checkout: o CEP vem logo depois do sobrenome (antes de País). Vale para o checkout clássico
 * e para a ordem dos campos nos dados enviados pelo WooCommerce; o checkout em blocos usa também o CSS do tema.
 *
 * @param array $campos Campos padrão de endereço.
 * @return array
 */
function guiaastral_ordem_campos_endereco( $campos ) {
	if ( isset( $campos['postcode'] ) ) {
		$campos['postcode']['priority'] = 25;
	}
	if ( isset( $campos['country'] ) ) {
		$campos['country']['priority'] = 40;
	}
	return $campos;
}
add_filter( 'woocommerce_default_address_fields', 'guiaastral_ordem_campos_endereco', 99 );
