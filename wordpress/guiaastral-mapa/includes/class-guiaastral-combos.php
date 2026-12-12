<?php
/**
 * Combos: dois ou mais produtos juntos por um preço especial.
 *
 * Cada combo é cadastrado no painel (menu "Combos"): nome, produtos e preço do conjunto.
 * Quando todos os produtos do combo estão no carrinho, o desconto é aplicado sozinho (o preço de cada
 * produto baixa um pouco, proporcionalmente). Os produtos continuam como itens separados no pedido, então
 * o PDF e o email de cada um são gerados normalmente.
 *
 * Avisos "adicione X e pague menos" aparecem na página de cada produto e no carrinho.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Combos {

	const TIPO = 'ga_combo';

	public static function iniciar() {
		add_action( 'init', array( __CLASS__, 'registrar_tipo' ) );
		add_action( 'add_meta_boxes', array( __CLASS__, 'caixas' ) );
		add_action( 'save_post_' . self::TIPO, array( __CLASS__, 'salvar' ) );
		add_filter( 'manage_' . self::TIPO . '_posts_columns', array( __CLASS__, 'colunas' ) );
		add_action( 'manage_' . self::TIPO . '_posts_custom_column', array( __CLASS__, 'coluna' ), 10, 2 );
		add_action( 'admin_init', array( __CLASS__, 'criar_exemplos' ) );

		add_action( 'woocommerce_before_calculate_totals', array( __CLASS__, 'aplicar_descontos' ), 20 );
		add_action( 'woocommerce_before_add_to_cart_button', array( __CLASS__, 'aviso_produto' ), 99 );
		add_action( 'woocommerce_before_add_to_cart_button', array( __CLASS__, 'campo_combo' ), 98 );
		add_filter( 'woocommerce_add_to_cart_redirect', array( __CLASS__, 'proximo_do_combo' ), 20, 1 );
		add_filter( 'render_block_woocommerce/cart', array( __CLASS__, 'aviso_carrinho' ), 10, 1 );
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'estilo' ) );
		add_shortcode( 'guiaastral_combos', array( __CLASS__, 'shortcode' ) );
	}

	public static function registrar_tipo() {
		register_post_type(
			self::TIPO,
			array(
				'labels'          => array(
					'name'          => 'Combos',
					'singular_name' => 'Combo',
					'menu_name'     => 'Combos',
					'add_new'       => 'Adicionar combo',
					'add_new_item'  => 'Adicionar combo',
					'edit_item'     => 'Editar combo',
					'all_items'     => 'Todos os combos',
					'not_found'     => 'Nenhum combo cadastrado.',
				),
				'public'          => false,
				'show_ui'         => true,
				'show_in_menu'    => true,
				'show_in_rest'    => false,
				'menu_position'   => 27,
				'menu_icon'       => 'dashicons-tag',
				'supports'        => array( 'title' ),
				'capability_type' => 'post',
			)
		);
	}

	// ---------- Dados ----------

	/** Combos publicados válidos: array de [ id, nome, produtos (ids), preco ]. */
	public static function combos() {
		static $cache = null;
		if ( null !== $cache ) {
			return $cache;
		}
		$cache = array();
		$posts = get_posts(
			array(
				'post_type'      => self::TIPO,
				'post_status'    => 'publish',
				'posts_per_page' => 50,
				'orderby'        => 'menu_order title',
				'order'          => 'ASC',
			)
		);
		foreach ( $posts as $p ) {
			$produtos = array_values( array_unique( array_filter( array_map( 'absint', (array) get_post_meta( $p->ID, '_ga_combo_produtos', true ) ) ) ) );
			$preco    = (float) get_post_meta( $p->ID, '_ga_combo_preco', true );
			if ( count( $produtos ) < 2 || $preco <= 0 ) {
				continue;
			}
			$cache[] = array(
				'id'       => $p->ID,
				'nome'     => $p->post_title,
				'produtos' => $produtos,
				'preco'    => $preco,
			);
		}
		return $cache;
	}

	private static function preco_normal( $produtos ) {
		$soma = 0.0;
		foreach ( $produtos as $id ) {
			$p = wc_get_product( $id );
			if ( ! $p ) {
				return 0.0;
			}
			$soma += (float) $p->get_price();
		}
		return $soma;
	}

	private static function dinheiro( $valor ) {
		return 'R$ ' . number_format( (float) $valor, 2, ',', '.' );
	}

	private static function nome_produto( $id ) {
		$p = wc_get_product( $id );
		return $p ? $p->get_name() : '';
	}

	/** IDs de produto presentes no carrinho => quantidade. */
	private static function no_carrinho() {
		$ids = array();
		if ( function_exists( 'WC' ) && WC()->cart ) {
			foreach ( WC()->cart->get_cart() as $item ) {
				$id         = (int) $item['product_id'];
				$ids[ $id ] = ( $ids[ $id ] ?? 0 ) + (int) $item['quantity'];
			}
		}
		return $ids;
	}

	// ---------- Desconto no carrinho ----------

	/**
	 * Produtos "equivalentes" a $id: os que estão marcados na mesma lista de WooCommerce > GuiaAstral
	 * (por exemplo, dois produtos de Mapa Astral). Assim o combo vale mesmo que o cliente leve
	 * outro produto do mesmo tipo.
	 */
	private static function grupo( $id ) {
		$listas = array(
			GuiaAstral_Config::produtos(),
			GuiaAstral_Config::produtos_sinastria(),
			GuiaAstral_Config::produtos_revolucao(),
			GuiaAstral_Config::produtos_previsoes(),
			GuiaAstral_Config::produtos_dinheiro(),
			GuiaAstral_Config::produtos_sexualidade(),
			GuiaAstral_Config::produtos_tarot(),
		);
		foreach ( $listas as $lista ) {
			if ( in_array( (int) $id, $lista, true ) ) {
				return $lista;
			}
		}
		return array( (int) $id );
	}

	/** Preço normal de um item do carrinho (sem desconto de combo). */
	private static function preco_base( $item ) {
		$p = wc_get_product( $item['variation_id'] ? $item['variation_id'] : $item['product_id'] );
		return $p ? (float) $p->get_price() : (float) $item['data']->get_price();
	}

	/**
	 * Aplica os combos baixando o preço dos itens do carrinho (o desconto aparece na própria linha
	 * do produto, no carrinho em blocos, no checkout, no pedido e no email). Os produtos continuam
	 * como itens separados, então o PDF de cada um é gerado normalmente.
	 */
	public static function aplicar_descontos( $carrinho ) {
		if ( is_admin() && ! defined( 'DOING_AJAX' ) && ! defined( 'REST_REQUEST' ) ) {
			return;
		}
		$itens = $carrinho->get_cart();
		if ( ! $itens ) {
			return;
		}
		// Sempre parte do preço normal: este gancho roda mais de uma vez por pedido.
		$base = array();
		foreach ( $itens as $chave => $item ) {
			$base[ $chave ] = self::preco_base( $item );
			$item['data']->set_price( $base[ $chave ] );
		}

		$candidatos = array();
		foreach ( self::combos() as $c ) {
			$normal = 0.0;
			foreach ( $c['produtos'] as $id ) {
				$achou = false;
				foreach ( $itens as $chave => $item ) {
					if ( in_array( (int) $item['product_id'], self::grupo( $id ), true ) ) {
						$achou = true;
						break;
					}
				}
				if ( ! $achou ) {
					continue 2;
				}
			}
			$normal = self::preco_normal( $c['produtos'] );
			if ( $normal - $c['preco'] > 0.009 ) {
				$c['desconto'] = $normal - $c['preco'];
				$candidatos[]  = $c;
			}
		}
		usort(
			$candidatos,
			function ( $a, $b ) {
				return $b['desconto'] <=> $a['desconto'];
			}
		);

		$usadas  = array(); // chaves do carrinho já em algum combo
		$reducao = array(); // chave => valor total a abater na linha
		foreach ( $candidatos as $c ) {
			$escolhidas = array();
			foreach ( $c['produtos'] as $id ) {
				foreach ( $itens as $chave => $item ) {
					if ( ! in_array( $chave, $usadas, true ) && ! in_array( $chave, $escolhidas, true ) && in_array( (int) $item['product_id'], self::grupo( $id ), true ) ) {
						$escolhidas[] = $chave;
						continue 2;
					}
				}
				continue 2; // faltou um produto livre
			}
			$vezes  = PHP_INT_MAX;
			$normal = 0.0;
			foreach ( $escolhidas as $chave ) {
				$vezes   = min( $vezes, (int) $itens[ $chave ]['quantity'] );
				$normal += $base[ $chave ];
			}
			$desconto = ( $normal - $c['preco'] ) * $vezes;
			if ( $desconto <= 0.009 || $normal <= 0 ) {
				continue;
			}
			$resto = $desconto;
			$ultima = end( $escolhidas );
			foreach ( $escolhidas as $chave ) {
				$parte = ( $chave === $ultima ) ? $resto : round( $desconto * $base[ $chave ] / ( $normal * $vezes ) * $vezes, 2 );
				$parte = min( $parte, $base[ $chave ] * (int) $itens[ $chave ]['quantity'] );
				$reducao[ $chave ] = ( $reducao[ $chave ] ?? 0 ) + $parte;
				$resto            -= $parte;
				$usadas[]          = $chave;
			}
		}
		foreach ( $reducao as $chave => $valor ) {
			$qtd = max( 1, (int) $itens[ $chave ]['quantity'] );
			$itens[ $chave ]['data']->set_price( max( 0, round( $base[ $chave ] - $valor / $qtd, 4 ) ) );
		}
	}

	/** IDs de produtos que já estão em um combo aplicado (para não sugerir de novo). */
	private static function combo_aplicado( $combo, $presentes ) {
		foreach ( $combo['produtos'] as $id ) {
			if ( empty( $presentes[ $id ] ) ) {
				return false;
			}
		}
		return true;
	}

	// ---------- Avisos ----------

	public static function estilo() {
		if ( ! is_product() && ! is_cart() && ! is_checkout() ) {
			return;
		}
		wp_register_style( 'guiaastral-combos', false, array(), GUIAASTRAL_VERSAO );
		wp_enqueue_style( 'guiaastral-combos' );
		wp_add_inline_style(
			'guiaastral-combos',
			'.ga-combo-aviso{background:#f3f7f1;border:1px solid #1f4d36;border-left-width:5px;border-radius:8px;padding:12px 16px;margin:0 0 18px;font-size:.95em;line-height:1.5;color:#1c2b22}'
			. '.ga-combo-aviso strong{color:#1f4d36}.ga-combo-aviso a{font-weight:700;color:#1f4d36;text-decoration:underline}'
			. '.ga-combo-aviso.ga-combo-ok{background:#e8f4ec}.ga-combo-aviso + .ga-combo-aviso{margin-top:-8px}'
		);
	}

	/** Endereço do produto marcando que a pessoa está montando o combo $combo_id. */
	private static function url_combo( $produto_id, $combo_id ) {
		return add_query_arg( 'combo', (int) $combo_id, get_permalink( $produto_id ) );
	}

	private static function combo_por_id( $id ) {
		foreach ( self::combos() as $c ) {
			if ( (int) $c['id'] === (int) $id ) {
				return $c;
			}
		}
		return null;
	}

	/**
	 * Cada produto pede dados de nascimento na própria página, então um combo é montado em etapas:
	 * a página do produto leva o combo no formulário (campo escondido) e mostra em que passo a pessoa está.
	 */
	public static function campo_combo() {
		global $product;
		if ( ! $product instanceof WC_Product || empty( $_GET['combo'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
			return;
		}
		$c = self::combo_por_id( absint( $_GET['combo'] ) ); // phpcs:ignore WordPress.Security.NonceVerification
		if ( ! $c || ! in_array( $product->get_id(), $c['produtos'], true ) ) {
			return;
		}
		$presentes = self::no_carrinho();
		$feitos    = 0;
		foreach ( $c['produtos'] as $id ) {
			if ( ! empty( $presentes[ $id ] ) ) {
				++$feitos;
			}
		}
		$passo = min( count( $c['produtos'] ), $feitos + 1 );
		echo '<input type="hidden" name="ga_combo" value="' . esc_attr( $c['id'] ) . '">';
		echo '<div class="ga-combo-aviso"><strong>' . esc_html( $c['nome'] ) . ' — passo ' . (int) $passo . ' de ' . count( $c['produtos'] ) . ':</strong> preencha os dados abaixo e clique em adicionar. Em seguida levamos você ao próximo produto do combo.</div>';
	}

	/** Depois de adicionar um produto do combo, leva ao próximo que falta (ou ao carrinho). */
	public static function proximo_do_combo( $url ) {
		if ( empty( $_REQUEST['ga_combo'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
			return $url;
		}
		$c = self::combo_por_id( absint( $_REQUEST['ga_combo'] ) ); // phpcs:ignore WordPress.Security.NonceVerification
		if ( ! $c ) {
			return $url;
		}
		$presentes = self::no_carrinho();
		foreach ( $c['produtos'] as $id ) {
			if ( empty( $presentes[ $id ] ) ) {
				wc_add_notice( 'Ótimo! Agora preencha os dados do próximo produto do combo para o desconto valer.', 'notice' );
				return self::url_combo( $id, $c['id'] );
			}
		}
		return wc_get_cart_url();
	}

	/** Aviso de um combo para a página do produto $produto_id. */
	public static function aviso_produto() {
		global $product;
		if ( ! $product instanceof WC_Product ) {
			return;
		}
		$id        = $product->get_id();
		$presentes = self::no_carrinho();
		$html      = '';
		foreach ( self::combos() as $c ) {
			if ( ! in_array( $id, $c['produtos'], true ) ) {
				continue;
			}
			$normal = self::preco_normal( $c['produtos'] );
			$econ   = $normal - $c['preco'];
			if ( $econ <= 0.009 ) {
				continue;
			}
			$faltam = array();
			foreach ( $c['produtos'] as $outro ) {
				if ( $outro !== $id && empty( $presentes[ $outro ] ) ) {
					$faltam[] = $outro;
				}
			}
			if ( ! $faltam ) {
				$html .= '<div class="ga-combo-aviso ga-combo-ok">✔ <strong>' . esc_html( $c['nome'] ) . ':</strong> o combo está valendo no seu carrinho. Você paga ' . esc_html( self::dinheiro( $c['preco'] ) ) . ' pelos dois.</div>';
				continue;
			}
			$links = array();
			foreach ( $faltam as $f ) {
				$nome = self::nome_produto( $f );
				if ( $nome ) {
					$links[] = '<a href="' . esc_url( self::url_combo( $f, $c['id'] ) ) . '">' . esc_html( $nome ) . '</a>';
				}
			}
			if ( ! $links ) {
				continue;
			}
			$html .= '<div class="ga-combo-aviso"><strong>' . esc_html( $c['nome'] ) . ':</strong> adicione ' . implode( ' e ', $links ) . ' e pague menos. Os dois por ' . esc_html( self::dinheiro( $c['preco'] ) ) . ' (você economiza ' . esc_html( self::dinheiro( $econ ) ) . '). O desconto é aplicado sozinho no carrinho.</div>';
		}
		echo $html; // phpcs:ignore WordPress.Security.EscapeOutput -- montado com esc_*.
	}

	/** Aviso no topo do carrinho. */
	public static function aviso_carrinho( $conteudo ) {
		$presentes = self::no_carrinho();
		if ( ! $presentes ) {
			return $conteudo;
		}
		$html = '';
		foreach ( self::combos() as $c ) {
			$tem = array();
			$sem = array();
			foreach ( $c['produtos'] as $id ) {
				if ( ! empty( $presentes[ $id ] ) ) {
					$tem[] = $id;
				} else {
					$sem[] = $id;
				}
			}
			$normal = self::preco_normal( $c['produtos'] );
			$econ   = $normal - $c['preco'];
			if ( ! $tem || $econ <= 0.009 ) {
				continue;
			}
			if ( ! $sem ) {
				$html .= '<div class="ga-combo-aviso ga-combo-ok">✔ <strong>' . esc_html( $c['nome'] ) . ' aplicado:</strong> você economizou ' . esc_html( self::dinheiro( $econ ) ) . '.</div>';
				continue;
			}
			$links = array();
			foreach ( $sem as $f ) {
				$nome = self::nome_produto( $f );
				if ( $nome ) {
					$links[] = '<a href="' . esc_url( self::url_combo( $f, $c['id'] ) ) . '">' . esc_html( $nome ) . '</a>';
				}
			}
			if ( ! $links ) {
				continue;
			}
			$html .= '<div class="ga-combo-aviso"><strong>' . esc_html( $c['nome'] ) . ':</strong> adicione ' . implode( ' e ', $links ) . ' e pague ' . esc_html( self::dinheiro( $c['preco'] ) ) . ' pelos dois (economize ' . esc_html( self::dinheiro( $econ ) ) . ').</div>';
		}
		return $html . $conteudo;
	}


	/** Vitrine de combos (home): [guiaastral_combos]. Sem combos ativos, devolve só uma marca vazia (o tema esconde a seção). */
	public static function shortcode() {
		$cards = '';
		foreach ( self::combos() as $c ) {
			$normal = self::preco_normal( $c['produtos'] );
			$econ   = $normal - $c['preco'];
			if ( $econ <= 0.009 ) {
				continue;
			}
			$itens = '';
			foreach ( $c['produtos'] as $id ) {
				$nome = self::nome_produto( $id );
				if ( $nome ) {
					$itens .= '<li><a href="' . esc_url( self::url_combo( $id, $c['id'] ) ) . '">' . esc_html( $nome ) . '</a></li>';
				}
			}
			$primeiro = self::url_combo( $c['produtos'][0], $c['id'] );
			$pct      = $normal > 0 ? (int) round( $econ / $normal * 100 ) : 0;
			$cards   .= '<div class="ga-combo-card"><span class="ga-combo-selo">Economize ' . esc_html( self::dinheiro( $econ ) ) . ( $pct ? ' (' . $pct . '%)' : '' ) . '</span>'
				. '<h3>' . esc_html( $c['nome'] ) . '</h3><ul>' . $itens . '</ul>'
				. '<p class="ga-combo-preco"><s>' . esc_html( self::dinheiro( $normal ) ) . '</s> <strong>' . esc_html( self::dinheiro( $c['preco'] ) ) . '</strong></p>'
				. '<a class="ga-combo-botao" href="' . esc_url( $primeiro ) . '">Quero o combo</a>'
				. '<p class="ga-combo-nota">Você preenche os dados de um e depois do outro, e o desconto é aplicado sozinho no carrinho.</p></div>';
		}
		if ( ! $cards ) {
			return '<span class="ga-vazio"></span>';
		}
		$css = '<style>.ga-combos-grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;max-width:860px;margin:0 auto}'
			. '.ga-combo-card{background:#fff;border:1px solid #EADFCB;border-top:5px solid #DFB365;border-radius:14px;padding:26px 24px;text-align:center;box-shadow:0 6px 20px rgba(14,20,38,.08)}'
			. '.ga-combo-card h3{margin:12px 0 8px;font-size:1.25rem}.ga-combo-card ul{list-style:none;margin:0 0 12px;padding:0}.ga-combo-card li{margin:4px 0}.ga-combo-card li a{color:#1F2A44;text-decoration:none;border-bottom:1px dotted #8A6420}'
			. '.ga-combo-selo{display:inline-block;background:#1f4d36;color:#fff;border-radius:999px;padding:4px 14px;font-size:.8rem;font-weight:700}'
			. '.ga-combo-preco{margin:8px 0 16px}.ga-combo-preco s{color:#8a8f9c;margin-right:8px}.ga-combo-preco strong{font-size:1.8rem;color:#1f4d36}'
			. '.ga-combo-botao{display:inline-block;background:#1f4d36;color:#fff!important;border-radius:999px;padding:12px 28px;font-weight:700;text-decoration:none}.ga-combo-botao:hover{background:#163a29}'
			. '.ga-combo-nota{margin:12px 0 0;font-size:.82rem;color:#4A5368}</style>';
		return $css . '<div class="ga-combos-grade">' . $cards . '</div>';
	}

	// ---------- Painel ----------

	public static function caixas() {
		add_meta_box( 'ga_combo_dados', 'Produtos e preço do combo', array( __CLASS__, 'caixa' ), self::TIPO, 'normal', 'high' );
	}

	public static function caixa( $post ) {
		wp_nonce_field( 'ga_combo', 'ga_combo_nonce' );
		$sel   = array_map( 'absint', (array) get_post_meta( $post->ID, '_ga_combo_produtos', true ) );
		$preco = get_post_meta( $post->ID, '_ga_combo_preco', true );
		$prods = get_posts(
			array(
				'post_type'      => 'product',
				'post_status'    => 'publish',
				'posts_per_page' => 100,
				'orderby'        => 'title',
				'order'          => 'ASC',
			)
		);
		?>
		<p><strong>Produtos do combo</strong> (marque dois ou mais). O desconto vale quando todos estiverem no carrinho.</p>
		<?php foreach ( $prods as $p ) : ?>
			<?php $pr = wc_get_product( $p->ID ); ?>
			<p style="margin:4px 0"><label><input type="checkbox" name="ga_combo_produtos[]" value="<?php echo esc_attr( $p->ID ); ?>" <?php checked( in_array( $p->ID, $sel, true ) ); ?>>
				<?php echo esc_html( $p->post_title ); ?> <span style="color:#777">(<?php echo esc_html( $pr ? self::dinheiro( $pr->get_price() ) : '' ); ?>)</span></label></p>
		<?php endforeach; ?>
		<p style="margin-top:16px"><label for="ga_combo_preco"><strong>Preço do combo (valor total dos produtos juntos), em reais</strong></label></p>
		<p><input type="text" id="ga_combo_preco" name="ga_combo_preco" inputmode="decimal" value="<?php echo esc_attr( $preco ? number_format( (float) $preco, 2, ',', '' ) : '' ); ?>" placeholder="139,90" style="width:140px"></p>
		<?php
		if ( $sel && $preco ) {
			$normal = self::preco_normal( $sel );
			printf(
				'<p class="description">Somando os produtos separados: <strong>%s</strong>. Com o combo: <strong>%s</strong>. O cliente economiza <strong>%s</strong>.</p>',
				esc_html( self::dinheiro( $normal ) ),
				esc_html( self::dinheiro( $preco ) ),
				esc_html( self::dinheiro( $normal - (float) $preco ) )
			);
		}
		?>
		<p class="description">O título lá em cima é o nome do combo, que aparece para o cliente (ex.: "Combo Mapa + Sinastria"). Para desligar um combo sem apagar, deixe-o como rascunho. Cada produto continua no pedido, então o PDF de cada um é gerado normalmente.</p>
		<?php
	}

	public static function salvar( $post_id ) {
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! isset( $_POST['ga_combo_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['ga_combo_nonce'] ) ), 'ga_combo' ) ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}
		$produtos = array_values( array_unique( array_filter( array_map( 'absint', (array) ( $_POST['ga_combo_produtos'] ?? array() ) ) ) ) );
		update_post_meta( $post_id, '_ga_combo_produtos', $produtos );
		$bruto = str_replace( array( 'R$', ' ' ), '', sanitize_text_field( wp_unslash( $_POST['ga_combo_preco'] ?? '' ) ) );
		if ( false !== strpos( $bruto, ',' ) ) {
			$bruto = str_replace( '.', '', $bruto );
			$bruto = str_replace( ',', '.', $bruto );
		}
		update_post_meta( $post_id, '_ga_combo_preco', max( 0, round( (float) $bruto, 2 ) ) );
	}

	public static function colunas( $colunas ) {
		$colunas['ga_produtos'] = 'Produtos';
		$colunas['ga_preco']    = 'Preço do combo';
		return $colunas;
	}

	public static function coluna( $coluna, $post_id ) {
		if ( 'ga_produtos' === $coluna ) {
			$nomes = array();
			foreach ( (array) get_post_meta( $post_id, '_ga_combo_produtos', true ) as $id ) {
				$nomes[] = self::nome_produto( absint( $id ) );
			}
			echo esc_html( implode( ' + ', array_filter( $nomes ) ) );
		} elseif ( 'ga_preco' === $coluna ) {
			$preco = (float) get_post_meta( $post_id, '_ga_combo_preco', true );
			echo esc_html( $preco ? self::dinheiro( $preco ) : '—' );
		}
	}

	/** Cria os dois primeiros combos uma única vez, se os produtos já existirem (preço editável). */
	public static function criar_exemplos() {
		if ( get_option( 'guiaastral_combos_iniciais' ) || ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$astral = GuiaAstral_Config::produtos();
		$sina   = GuiaAstral_Config::produtos_sinastria();
		$din    = GuiaAstral_Config::produtos_dinheiro();
		$sex    = GuiaAstral_Config::produtos_sexualidade();
		// Se os produtos ainda não foram marcados em WooCommerce > GuiaAstral, procura pelo endereço (slug).
		$por_slug = function ( $lista, $slug ) {
			if ( $lista ) {
				return $lista;
			}
			$p = get_page_by_path( $slug, OBJECT, 'product' );
			return $p ? array( $p->ID ) : array();
		};
		$astral = $por_slug( $astral, 'mapa-astral-completo' );
		$sina   = $por_slug( $sina, 'sinastria-amorosa' );
		$din    = $por_slug( $din, 'mapa-do-dinheiro' );
		$sex    = $por_slug( $sex, 'mapa-da-sexualidade' );
		$pares  = array(
			array( 'Combo Mapa Astral + Sinastria', $astral[0] ?? 0, $sina[0] ?? 0 ),
			array( 'Combo Mapa do Dinheiro + Mapa da Sexualidade', $din[0] ?? 0, $sex[0] ?? 0 ),
		);
		if ( ! $astral || ! $sina || ! $din || ! $sex ) {
			return; // espera os produtos serem marcados nas configurações; tenta de novo depois
		}
		update_option( 'guiaastral_combos_iniciais', 1 );
		foreach ( $pares as $par ) {
			$id = wp_insert_post(
				array(
					'post_type'   => self::TIPO,
					'post_status' => 'publish',
					'post_title'  => $par[0],
				)
			);
			if ( $id && ! is_wp_error( $id ) ) {
				update_post_meta( $id, '_ga_combo_produtos', array( (int) $par[1], (int) $par[2] ) );
				update_post_meta( $id, '_ga_combo_preco', 139.90 );
			}
		}
	}
}
