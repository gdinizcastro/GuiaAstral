<?php
/**
 * Formulário de nascimento na página do produto, validação e cópia dos dados
 * para o carrinho e para o pedido.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Formulario {

	const META_PRODUTO = '_guiaastral_mapa';
	const META_DADOS   = '_guiaastral_dados';

	public static function iniciar() {
		// Produto: caixa "Produto de mapa astral"
		add_action( 'woocommerce_product_options_general_product_data', array( __CLASS__, 'campo_produto' ) );
		add_action( 'woocommerce_admin_process_product_object', array( __CLASS__, 'salvar_produto' ) );

		// Página do produto
		add_action( 'woocommerce_before_add_to_cart_button', array( __CLASS__, 'formulario' ) );
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'scripts' ) );
		add_filter( 'woocommerce_is_sold_individually', array( __CLASS__, 'vendido_individualmente' ), 10, 2 );
		add_filter( 'woocommerce_product_add_to_cart_url', array( __CLASS__, 'link_para_produto' ), 10, 2 );
		add_filter( 'woocommerce_product_add_to_cart_text', array( __CLASS__, 'texto_botao_loja' ), 10, 2 );
		add_filter( 'woocommerce_product_supports', array( __CLASS__, 'sem_ajax_na_loja' ), 10, 3 );

		// Carrinho e pedido
		add_filter( 'woocommerce_add_to_cart_validation', array( __CLASS__, 'validar' ), 10, 2 );
		add_filter( 'woocommerce_add_cart_item_data', array( __CLASS__, 'dados_no_carrinho' ), 10, 2 );
		add_filter( 'woocommerce_get_item_data', array( __CLASS__, 'mostrar_no_carrinho' ), 10, 2 );
		add_action( 'woocommerce_checkout_create_order_line_item', array( __CLASS__, 'dados_no_pedido' ), 10, 3 );
	}

	public static function e_produto_de_mapa( $produto ) {
		$produto = wc_get_product( $produto );
		if ( ! $produto ) {
			return false;
		}
		$id = $produto->get_parent_id() ? $produto->get_parent_id() : $produto->get_id();
		return in_array( $id, GuiaAstral_Config::produtos(), true )
			|| 'yes' === get_post_meta( $id, self::META_PRODUTO, true );
	}

	// ---------- Produto (painel) ----------

	public static function campo_produto() {
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_PRODUTO,
				'label'       => 'Produto de mapa astral',
				'description' => 'Pede os dados de nascimento e gera o PDF automaticamente após o pagamento.',
			)
		);
	}

	public static function salvar_produto( $produto ) {
		$produto->update_meta_data( self::META_PRODUTO, isset( $_POST[ self::META_PRODUTO ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
	}

	// ---------- Página do produto ----------

	public static function vendido_individualmente( $individual, $produto ) {
		return self::e_produto_de_mapa( $produto ) ? true : $individual;
	}

	/** Na vitrine, o botão leva à página do produto (onde fica o formulário). */
	public static function link_para_produto( $url, $produto ) {
		return self::e_produto_de_mapa( $produto ) ? $produto->get_permalink() : $url;
	}

	public static function texto_botao_loja( $texto, $produto ) {
		return self::e_produto_de_mapa( $produto ) && ! is_product() ? 'Preencher dados' : $texto;
	}

	public static function sem_ajax_na_loja( $suporta, $recurso, $produto ) {
		if ( 'ajax_add_to_cart' === $recurso && self::e_produto_de_mapa( $produto ) ) {
			return false;
		}
		return $suporta;
	}

	public static function scripts() {
		if ( ! is_product() || ! self::e_produto_de_mapa( get_the_ID() ) ) {
			return;
		}
		wp_enqueue_style( 'guiaastral-formulario', GUIAASTRAL_URL . 'assets/formulario.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_script( 'guiaastral-formulario', GUIAASTRAL_URL . 'assets/formulario.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script(
			'guiaastral-formulario',
			'GuiaAstral',
			array( 'urlCidades' => GuiaAstral_Config::url_servico() . '/cidades' )
		);
	}

	private static function valor( $campo ) {
		// phpcs:ignore WordPress.Security.NonceVerification -- o formulário de compra do WooCommerce não usa nonce.
		return isset( $_POST[ $campo ] ) ? sanitize_text_field( wp_unslash( $_POST[ $campo ] ) ) : '';
	}

	public static function formulario() {
		global $product;
		if ( ! self::e_produto_de_mapa( $product ) ) {
			return;
		}
		$hoje = wp_date( 'Y-m-d' );
		?>
		<fieldset class="guiaastral-form">
			<legend>Dados de nascimento</legend>

			<p class="ga-campo">
				<label for="ga-nome">Nome completo de quem vai receber o mapa</label>
				<input type="text" id="ga-nome" name="guiaastral_nome" maxlength="120" required autocomplete="name" value="<?php echo esc_attr( self::valor( 'guiaastral_nome' ) ); ?>">
			</p>

			<div class="ga-linha">
				<p class="ga-campo">
					<label for="ga-data">Data de nascimento</label>
					<input type="date" id="ga-data" name="guiaastral_data" min="1900-01-01" max="<?php echo esc_attr( $hoje ); ?>" required value="<?php echo esc_attr( self::valor( 'guiaastral_data' ) ); ?>">
				</p>
				<p class="ga-campo">
					<label for="ga-hora">Hora de nascimento</label>
					<input type="time" id="ga-hora" name="guiaastral_hora" value="<?php echo esc_attr( self::valor( 'guiaastral_hora' ) ); ?>">
				</p>
			</div>
			<p class="ga-opcao">
				<label><input type="checkbox" id="ga-sem-hora" name="guiaastral_sem_hora" value="1" <?php checked( '1', self::valor( 'guiaastral_sem_hora' ) ); ?>>
				Não sei a hora do nascimento</label>
				<span class="ga-ajuda" id="ga-aviso-hora" hidden>Sem a hora, o mapa sai sem ascendente e sem casas astrológicas. Se puder, confira a certidão de nascimento.</span>
			</p>

			<div class="ga-campo ga-cidade">
				<label for="ga-cidade">Cidade de nascimento</label>
				<input type="text" id="ga-cidade" name="guiaastral_cidade" required autocomplete="off" placeholder="Digite e escolha na lista" value="<?php echo esc_attr( self::valor( 'guiaastral_cidade' ) ); ?>"
					role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ga-sugestoes">
				<input type="hidden" id="ga-geonames-id" name="guiaastral_geonames_id" value="<?php echo esc_attr( self::valor( 'guiaastral_geonames_id' ) ); ?>">
				<ul id="ga-sugestoes" class="ga-sugestoes" role="listbox" hidden></ul>
			</div>

			<p class="ga-opcao">
				<label><input type="checkbox" name="guiaastral_autorizacao" value="1" required>
				Declaro que tenho 18 anos ou mais e, se o mapa for de outra pessoa, que ela autorizou o uso destes dados.</label>
			</p>
		</fieldset>
		<?php
	}

	// ---------- Validação e carrinho ----------

	/**
	 * Lê e valida os campos enviados. Devolve o array de dados ou uma lista de erros.
	 *
	 * @return array{dados: ?array, erros: string[]}
	 */
	public static function ler_formulario() {
		$erros   = array();
		$nome    = self::valor( 'guiaastral_nome' );
		$data    = self::valor( 'guiaastral_data' );
		$hora    = self::valor( 'guiaastral_hora' );
		$sem_hora = '1' === self::valor( 'guiaastral_sem_hora' );
		$cidade  = self::valor( 'guiaastral_cidade' );
		$geo_id  = absint( self::valor( 'guiaastral_geonames_id' ) );

		if ( '' === $nome ) {
			$erros[] = 'Informe o nome completo.';
		}
		$dt = DateTime::createFromFormat( '!Y-m-d', $data );
		if ( ! $dt || $dt->format( 'Y-m-d' ) !== $data || $data < '1900-01-01' || $data > wp_date( 'Y-m-d' ) ) {
			$erros[] = 'Informe uma data de nascimento válida.';
		}
		if ( $sem_hora ) {
			$hora = null;
		} elseif ( ! preg_match( '/^([01]\d|2[0-3]):[0-5]\d$/', $hora ) ) {
			$erros[] = 'Informe a hora de nascimento ou marque “Não sei a hora do nascimento”.';
		}
		if ( ! $geo_id || '' === $cidade ) {
			$erros[] = 'Escolha a cidade de nascimento na lista de sugestões.';
		}
		if ( '1' !== self::valor( 'guiaastral_autorizacao' ) ) {
			$erros[] = 'Confirme a autorização para uso dos dados de nascimento.';
		}

		if ( $erros ) {
			return array(
				'dados' => null,
				'erros' => $erros,
			);
		}
		return array(
			'dados' => array(
				'nome'        => $nome,
				'data'        => $data,
				'hora'        => $hora,
				'cidade'      => $cidade,
				'geonames_id' => $geo_id,
			),
			'erros' => array(),
		);
	}

	public static function validar( $valido, $produto_id ) {
		if ( ! self::e_produto_de_mapa( $produto_id ) ) {
			return $valido;
		}
		$r = self::ler_formulario();
		foreach ( $r['erros'] as $erro ) {
			wc_add_notice( $erro, 'error' );
		}
		return $valido && ! $r['erros'];
	}

	public static function dados_no_carrinho( $dados_item, $produto_id ) {
		if ( self::e_produto_de_mapa( $produto_id ) ) {
			$r = self::ler_formulario();
			if ( $r['dados'] ) {
				$dados_item['guiaastral'] = $r['dados'];
			}
		}
		return $dados_item;
	}

	/** Linhas mostradas no carrinho, no checkout e nos emails. */
	public static function linhas_visiveis( array $d ) {
		$data = DateTime::createFromFormat( '!Y-m-d', $d['data'] );
		$nascimento = $data ? $data->format( 'd/m/Y' ) : $d['data'];
		$nascimento .= $d['hora'] ? ' às ' . $d['hora'] : ' (hora desconhecida)';
		return array(
			'Mapa de'    => $d['nome'],
			'Nascimento' => $nascimento,
			'Cidade'     => $d['cidade'],
		);
	}

	public static function mostrar_no_carrinho( $itens, $item_carrinho ) {
		if ( ! empty( $item_carrinho['guiaastral'] ) ) {
			foreach ( self::linhas_visiveis( $item_carrinho['guiaastral'] ) as $rotulo => $valor ) {
				$itens[] = array(
					'key'   => $rotulo,
					'value' => esc_html( $valor ),
				);
			}
		}
		return $itens;
	}

	public static function dados_no_pedido( $item, $chave, $valores ) {
		if ( empty( $valores['guiaastral'] ) ) {
			return;
		}
		$d = $valores['guiaastral'];
		foreach ( self::linhas_visiveis( $d ) as $rotulo => $valor ) {
			$item->add_meta_data( $rotulo, $valor, true );
		}
		$item->add_meta_data( self::META_DADOS, $d, true );
	}
}
