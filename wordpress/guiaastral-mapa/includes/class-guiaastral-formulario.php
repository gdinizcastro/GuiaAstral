<?php
/**
 * Formulário de nascimento na página do produto, validação e cópia dos dados
 * para o carrinho e para o pedido.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Formulario {

	const META_PRODUTO   = '_guiaastral_mapa';
	const META_SINASTRIA = '_guiaastral_sinastria';
	const META_REVOLUCAO = '_guiaastral_revolucao';
	const META_PREVISOES = '_guiaastral_previsoes';
	const META_DINHEIRO  = '_guiaastral_dinheiro';
	const META_SEXUALIDADE = '_guiaastral_sexualidade';
	const META_TAROT     = '_guiaastral_tarot';
	const META_DADOS     = '_guiaastral_dados';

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

	private static function id_base( $produto ) {
		$produto = wc_get_product( $produto );
		if ( ! $produto ) {
			return 0;
		}
		return $produto->get_parent_id() ? $produto->get_parent_id() : $produto->get_id();
	}

	/** Produto que pede dados de nascimento: mapa astral, sinastria, revolução solar ou previsões. */
	public static function e_produto_de_mapa( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos(), true )
			|| 'yes' === get_post_meta( $id, self::META_PRODUTO, true )
			|| self::e_produto_de_sinastria( $id )
			|| self::e_produto_de_revolucao( $id )
			|| self::e_produto_de_previsoes( $id )
			|| self::e_produto_de_dinheiro( $id )
			|| self::e_produto_de_sexualidade( $id )
			|| self::e_produto_de_tarot( $id );
	}

	/** Produto de sinastria: pede os dados de duas pessoas. */
	public static function e_produto_de_sinastria( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_sinastria(), true )
			|| 'yes' === get_post_meta( $id, self::META_SINASTRIA, true );
	}

	/** Produto de revolução solar: pede também o ano e a cidade do aniversário. */
	public static function e_produto_de_revolucao( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_revolucao(), true )
			|| 'yes' === get_post_meta( $id, self::META_REVOLUCAO, true );
	}

	/** Produto de previsões do ano: pede também o ano (janeiro a dezembro). */
	public static function e_produto_de_previsoes( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_previsoes(), true )
			|| 'yes' === get_post_meta( $id, self::META_PREVISOES, true );
	}

	/** Produto de mapa do dinheiro: pede os dados de nascimento com hora obrigatória. */
	public static function e_produto_de_dinheiro( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_dinheiro(), true )
			|| 'yes' === get_post_meta( $id, self::META_DINHEIRO, true );
	}

	/** Produto de mapa da sexualidade (18+): hora obrigatória e confirmação de maioridade. */
	public static function e_produto_de_sexualidade( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_sexualidade(), true )
			|| 'yes' === get_post_meta( $id, self::META_SEXUALIDADE, true );
	}

	/** Produto de tiragem de tarot: não pede dados de nascimento, só nome, tema e pergunta. */
	public static function e_produto_de_tarot( $produto ) {
		$id = self::id_base( $produto );
		if ( ! $id ) {
			return false;
		}
		return in_array( $id, GuiaAstral_Config::produtos_tarot(), true )
			|| 'yes' === get_post_meta( $id, self::META_TAROT, true );
	}

	/** Os dados guardados no pedido são de uma tiragem de tarot? */
	public static function e_tarot( array $d ) {
		return isset( $d['tipo'] ) && 'tarot' === $d['tipo'];
	}

	/** Temas da tiragem de tarot (chave => rótulo). */
	public static function temas_tarot() {
		return array(
			'geral'       => 'Visão geral da minha vida',
			'amor'        => 'Amor e relacionamentos',
			'trabalho'    => 'Trabalho e dinheiro',
			'crescimento' => 'Crescimento pessoal',
		);
	}

	/** Os dados guardados no pedido são de um mapa da sexualidade? */
	public static function e_sexualidade( array $d ) {
		return isset( $d['tipo'] ) && 'sexualidade' === $d['tipo'];
	}

	/** A pessoa nascida em $data (AAAA-MM-DD) já tem 18 anos? */
	public static function tem_18_anos( $data ) {
		$nascimento = date_create_immutable( $data, wp_timezone() );
		if ( ! $nascimento ) {
			return false;
		}
		return $nascimento->modify( '+18 years' ) <= current_datetime();
	}

	/** Os dados guardados no pedido são de um mapa do dinheiro? */
	public static function e_dinheiro( array $d ) {
		return isset( $d['tipo'] ) && 'dinheiro' === $d['tipo'];
	}

	/** Os dados guardados no pedido são de previsões do ano? */
	public static function e_previsoes( array $d ) {
		return isset( $d['tipo'] ) && 'previsoes' === $d['tipo'] && ! empty( $d['previsoes'] );
	}

	/** Os dados guardados no pedido são de uma revolução solar? */
	public static function e_revolucao( array $d ) {
		return isset( $d['tipo'] ) && 'revolucao' === $d['tipo'] && ! empty( $d['revolucao'] );
	}

	/** Tipo de produto para a leitura do formulário: 'mapa', 'sinastria', 'revolucao', 'previsoes', 'dinheiro' ou 'sexualidade'. */
	public static function tipo_do_produto( $produto ) {
		if ( self::e_produto_de_sinastria( $produto ) ) {
			return 'sinastria';
		}
		if ( self::e_produto_de_previsoes( $produto ) ) {
			return 'previsoes';
		}
		if ( self::e_produto_de_dinheiro( $produto ) ) {
			return 'dinheiro';
		}
		if ( self::e_produto_de_sexualidade( $produto ) ) {
			return 'sexualidade';
		}
		if ( self::e_produto_de_tarot( $produto ) ) {
			return 'tarot';
		}
		return self::e_produto_de_revolucao( $produto ) ? 'revolucao' : 'mapa';
	}

	/** Os dados guardados no pedido são de uma sinastria? */
	public static function e_sinastria( array $d ) {
		return isset( $d['tipo'] ) && 'sinastria' === $d['tipo'] && ! empty( $d['pessoa2'] );
	}

	/** Ex.: "Mapa astral de Ana Souza" ou "Sinastria de Ana Souza e Bruno Lima". */
	public static function descricao( array $d ) {
		if ( self::e_sinastria( $d ) ) {
			return sprintf( 'Sinastria de %s e %s', $d['nome'], $d['pessoa2']['nome'] );
		}
		if ( self::e_revolucao( $d ) ) {
			return sprintf( 'Revolução Solar %d de %s', $d['revolucao']['ano'], $d['nome'] );
		}
		if ( self::e_previsoes( $d ) ) {
			return sprintf( 'Previsões %d de %s', $d['previsoes']['ano'], $d['nome'] );
		}
		if ( self::e_dinheiro( $d ) ) {
			return sprintf( 'Mapa do Dinheiro de %s', $d['nome'] );
		}
		if ( self::e_sexualidade( $d ) ) {
			return sprintf( 'Mapa da Sexualidade de %s', $d['nome'] );
		}
		if ( self::e_tarot( $d ) ) {
			return sprintf( 'Tiragem de Tarot de %s', $d['nome'] );
		}
		return sprintf( 'Mapa astral de %s', $d['nome'] );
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
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_SINASTRIA,
				'label'       => 'Produto de sinastria',
				'description' => 'Pede os dados de nascimento de duas pessoas e gera o PDF da sinastria.',
			)
		);
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_REVOLUCAO,
				'label'       => 'Produto de revolução solar',
				'description' => 'Pede os dados de nascimento, o ano e a cidade do aniversário e gera o PDF da Revolução Solar.',
			)
		);
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_PREVISOES,
				'label'       => 'Produto de previsões do ano',
				'description' => 'Pede os dados de nascimento e o ano e gera o PDF das Previsões do Ano.',
			)
		);
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_DINHEIRO,
				'label'       => 'Produto de mapa do dinheiro',
				'description' => 'Pede os dados de nascimento (com hora) e gera o PDF do Mapa do Dinheiro.',
			)
		);
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_TAROT,
				'label'       => 'Produto de tiragem de tarot',
				'description' => 'Pede nome, tema e pergunta (sem dados de nascimento) e gera o PDF da Tiragem de Tarot de 5 cartas.',
			)
		);
		woocommerce_wp_checkbox(
			array(
				'id'          => self::META_SEXUALIDADE,
				'label'       => 'Produto de mapa da sexualidade',
				'description' => 'Conteúdo 18+: pede os dados de nascimento (com hora) e a confirmação de maioridade, e gera o PDF do Mapa da Sexualidade.',
			)
		);
	}

	public static function salvar_produto( $produto ) {
		$produto->update_meta_data( self::META_PRODUTO, isset( $_POST[ self::META_PRODUTO ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_SINASTRIA, isset( $_POST[ self::META_SINASTRIA ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_REVOLUCAO, isset( $_POST[ self::META_REVOLUCAO ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_PREVISOES, isset( $_POST[ self::META_PREVISOES ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_DINHEIRO, isset( $_POST[ self::META_DINHEIRO ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_TAROT, isset( $_POST[ self::META_TAROT ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
		$produto->update_meta_data( self::META_SEXUALIDADE, isset( $_POST[ self::META_SEXUALIDADE ] ) ? 'yes' : 'no' ); // phpcs:ignore WordPress.Security.NonceVerification -- o WooCommerce já verificou.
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
		if ( self::e_produto_de_tarot( $product ) ) {
			self::campos_tarot();
			return;
		}
		$sinastria = self::e_produto_de_sinastria( $product );
		if ( $sinastria ) {
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento: pessoa 1', 'Nome completo da pessoa 1' );
			self::campos_pessoa( 'guiaastral2', 'ga2', 'Dados de nascimento: pessoa 2', 'Nome completo da pessoa 2' );
			$autorizacao = 'Declaro que tenho 18 anos ou mais e que a outra pessoa autorizou o uso dos dados de nascimento dela.';
		} elseif ( self::e_produto_de_revolucao( $product ) ) {
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento', 'Nome completo de quem vai receber a Revolução Solar', true );
			self::campos_aniversario();
			$autorizacao = 'Declaro que tenho 18 anos ou mais e, se a Revolução Solar for de outra pessoa, que ela autorizou o uso destes dados.';
		} elseif ( self::e_produto_de_previsoes( $product ) ) {
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento', 'Nome completo de quem vai receber as previsões' );
			self::campos_ano_previsoes();
			$autorizacao = 'Declaro que tenho 18 anos ou mais e, se as previsões forem de outra pessoa, que ela autorizou o uso destes dados.';
		} elseif ( self::e_produto_de_dinheiro( $product ) ) {
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento', 'Nome completo de quem vai receber o Mapa do Dinheiro', 'A hora exata é necessária para calcular as casas do dinheiro e a Parte da Fortuna. Ela costuma estar na certidão de nascimento.' );
			$autorizacao = 'Declaro que tenho 18 anos ou mais e, se o Mapa do Dinheiro for de outra pessoa, que ela autorizou o uso destes dados.';
		} elseif ( self::e_produto_de_sexualidade( $product ) ) {
			?>
			<div class="ga-aviso-18">
				<strong>Conteúdo para maiores de 18 anos.</strong>
				O Mapa da Sexualidade fala de afeto, desejo e intimidade de forma simbólica, elegante e sem conteúdo explícito.
				Ele não rotula orientação sexual nem identidade e não substitui orientação profissional.
			</div>
			<?php
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento', 'Nome completo de quem vai receber o Mapa da Sexualidade', 'A hora exata é necessária para calcular as casas 5, 7, 8 e 12, ligadas ao prazer, às parcerias e à intimidade. Ela costuma estar na certidão de nascimento.' );
			?>
			<p class="ga-opcao ga-autorizacao">
				<label><input type="checkbox" name="guiaastral_maior_18" value="1" required <?php checked( '1', self::valor( 'guiaastral_maior_18' ) ); ?>>
				Confirmo que tenho 18 anos ou mais e que quero receber um conteúdo adulto sobre afeto, desejo e intimidade.</label>
			</p>
			<?php
			$autorizacao = 'Se o Mapa da Sexualidade for de outra pessoa, declaro que ela também tem 18 anos ou mais e autorizou o uso destes dados.';
		} else {
			self::campos_pessoa( 'guiaastral', 'ga', 'Dados de nascimento', 'Nome completo de quem vai receber o mapa' );
			$autorizacao = 'Declaro que tenho 18 anos ou mais e, se o mapa for de outra pessoa, que ela autorizou o uso destes dados.';
		}
		?>
		<p class="ga-opcao ga-autorizacao">
			<label><input type="checkbox" name="guiaastral_autorizacao" value="1" required>
			<?php echo esc_html( $autorizacao ); ?></label>
		</p>
		<?php
	}

	/** Campos da tiragem de tarot: nome, tema e pergunta opcional. */
	private static function campos_tarot() {
		?>
		<fieldset class="guiaastral-form ga-pessoa">
			<legend>Sua tiragem de Tarot</legend>
			<p class="ga-campo">
				<label for="ga-tarot-nome">Nome de quem vai receber a tiragem</label>
				<input type="text" id="ga-tarot-nome" name="guiaastral_nome" maxlength="120" required autocomplete="name" value="<?php echo esc_attr( self::valor( 'guiaastral_nome' ) ); ?>">
			</p>
			<p class="ga-campo">
				<label for="ga-tarot-tema">Sobre o que você quer a leitura?</label>
				<select id="ga-tarot-tema" name="guiaastral_tema" required>
					<?php foreach ( self::temas_tarot() as $chave => $rotulo ) : ?>
					<option value="<?php echo esc_attr( $chave ); ?>" <?php selected( $chave, self::valor( 'guiaastral_tema' ) ); ?>><?php echo esc_html( $rotulo ); ?></option>
					<?php endforeach; ?>
				</select>
			</p>
			<p class="ga-campo">
				<label for="ga-tarot-pergunta">Sua pergunta (opcional)</label>
				<textarea id="ga-tarot-pergunta" name="guiaastral_pergunta" rows="3" maxlength="200" placeholder="Ex.: O que preciso entender sobre este momento?"><?php echo esc_textarea( self::valor( 'guiaastral_pergunta' ) ); ?></textarea>
				<span class="ga-ajuda">Não é preciso informar data nem hora de nascimento. As cinco cartas são sorteadas quando o pagamento é confirmado.</span>
			</p>
		</fieldset>
		<p class="ga-opcao ga-autorizacao">
			<label><input type="checkbox" name="guiaastral_autorizacao" value="1" required>
			Declaro que tenho 18 anos ou mais e que entendo que o Tarot é uma ferramenta de reflexão e entretenimento, e não uma previsão certa do futuro.</label>
		</p>
		<?php
	}

	/**
	 * Campos de uma pessoa. $campo é o prefixo dos nomes enviados (guiaastral, guiaastral2)
	 * e $id o prefixo dos ids no HTML (ga, ga2), que o formulario.js usa.
	 * $hora_obrigatoria: true (texto da revolução solar) ou o texto de ajuda que explica por que a hora é obrigatória.
	 */
	private static function campos_pessoa( $campo, $id, $legenda, $rotulo_nome, $hora_obrigatoria = false ) {
		$hoje       = wp_date( 'Y-m-d' );
		$ajuda_hora = is_string( $hora_obrigatoria ) ? $hora_obrigatoria : 'A hora exata é necessária para calcular as casas do seu ano. Ela costuma estar na certidão de nascimento.';
		?>
		<fieldset class="guiaastral-form ga-pessoa" data-prefixo="<?php echo esc_attr( $id ); ?>">
			<legend><?php echo esc_html( $legenda ); ?></legend>

			<p class="ga-campo">
				<label for="<?php echo esc_attr( $id ); ?>-nome"><?php echo esc_html( $rotulo_nome ); ?></label>
				<input type="text" id="<?php echo esc_attr( $id ); ?>-nome" name="<?php echo esc_attr( $campo ); ?>_nome" maxlength="120" required autocomplete="<?php echo 'ga' === $id ? 'name' : 'off'; ?>" value="<?php echo esc_attr( self::valor( $campo . '_nome' ) ); ?>">
			</p>

			<div class="ga-linha">
				<p class="ga-campo">
					<label for="<?php echo esc_attr( $id ); ?>-data">Data de nascimento</label>
					<input type="date" id="<?php echo esc_attr( $id ); ?>-data" name="<?php echo esc_attr( $campo ); ?>_data" min="1900-01-01" max="<?php echo esc_attr( $hoje ); ?>" required value="<?php echo esc_attr( self::valor( $campo . '_data' ) ); ?>">
				</p>
				<p class="ga-campo">
					<label for="<?php echo esc_attr( $id ); ?>-hora">Hora de nascimento</label>
					<input type="time" id="<?php echo esc_attr( $id ); ?>-hora" name="<?php echo esc_attr( $campo ); ?>_hora" <?php echo $hora_obrigatoria ? 'required' : ''; ?> value="<?php echo esc_attr( self::valor( $campo . '_hora' ) ); ?>">
				</p>
			</div>
			<?php if ( $hora_obrigatoria ) : ?>
			<p class="ga-opcao"><span class="ga-ajuda"><?php echo esc_html( $ajuda_hora ); ?></span></p>
			<?php else : ?>
			<p class="ga-opcao">
				<label><input type="checkbox" id="<?php echo esc_attr( $id ); ?>-sem-hora" name="<?php echo esc_attr( $campo ); ?>_sem_hora" value="1" <?php checked( '1', self::valor( $campo . '_sem_hora' ) ); ?>>
				Não sei a hora do nascimento</label>
				<span class="ga-ajuda" id="<?php echo esc_attr( $id ); ?>-aviso-hora" hidden>Sem a hora, algumas partes ficam menos precisas (ascendente, casas e a posição exata da Lua). Se puder, confira a certidão de nascimento.</span>
			</p>
			<?php endif; ?>

			<div class="ga-campo ga-cidade">
				<label for="<?php echo esc_attr( $id ); ?>-cidade">Cidade de nascimento</label>
				<input type="text" id="<?php echo esc_attr( $id ); ?>-cidade" name="<?php echo esc_attr( $campo ); ?>_cidade" required autocomplete="off" placeholder="Digite e escolha na lista" value="<?php echo esc_attr( self::valor( $campo . '_cidade' ) ); ?>"
					role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="<?php echo esc_attr( $id ); ?>-sugestoes">
				<input type="hidden" id="<?php echo esc_attr( $id ); ?>-geonames-id" name="<?php echo esc_attr( $campo ); ?>_geonames_id" value="<?php echo esc_attr( self::valor( $campo . '_geonames_id' ) ); ?>">
				<ul id="<?php echo esc_attr( $id ); ?>-sugestoes" class="ga-sugestoes" role="listbox" hidden></ul>
			</div>
		</fieldset>
		<?php
	}

	/** Anos que podem ser escolhidos na revolução solar (o mesmo intervalo aceito pelo serviço). */
	public static function anos_revolucao() {
		$ano = (int) wp_date( 'Y' );
		return array( $ano - 1, $ano, $ano + 1, $ano + 2 );
	}

	/** Ano e cidade onde a pessoa vai estar no aniversário (revolução solar). */
	private static function campos_aniversario() {
		$ano_atual = (int) wp_date( 'Y' );
		$escolhido = absint( self::valor( 'guiaastral_rs_ano' ) );
		?>
		<fieldset class="guiaastral-form ga-pessoa ga-aniversario" data-prefixo="ga3">
			<legend>Seu aniversário</legend>

			<p class="ga-campo">
				<label for="ga3-ano">Para qual aniversário?</label>
				<select id="ga3-ano" name="guiaastral_rs_ano" required>
					<?php foreach ( self::anos_revolucao() as $ano ) : ?>
					<option value="<?php echo esc_attr( $ano ); ?>" <?php selected( $escolhido ? $escolhido : $ano_atual, $ano ); ?>><?php echo esc_html( $ano ); ?></option>
					<?php endforeach; ?>
				</select>
				<span class="ga-ajuda">A Revolução Solar vale de um aniversário até o seguinte. Escolha o ano do aniversário que abre o ciclo que você quer conhecer.</span>
			</p>

			<div class="ga-campo ga-cidade">
				<label for="ga3-cidade">Cidade onde você vai estar no aniversário</label>
				<input type="text" id="ga3-cidade" name="guiaastral_rs_cidade" required autocomplete="off" placeholder="Digite e escolha na lista" value="<?php echo esc_attr( self::valor( 'guiaastral_rs_cidade' ) ); ?>"
					role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ga3-sugestoes">
				<input type="hidden" id="ga3-geonames-id" name="guiaastral_rs_geonames_id" value="<?php echo esc_attr( self::valor( 'guiaastral_rs_geonames_id' ) ); ?>">
				<ul id="ga3-sugestoes" class="ga-sugestoes" role="listbox" hidden></ul>
				<span class="ga-ajuda">Se ainda não souber, coloque a cidade onde você mora. Ela muda o ascendente e as casas do seu ano.</span>
			</div>
		</fieldset>
		<?php
	}

	/** Anos que podem ser escolhidos nas previsões (este e o próximo). */
	public static function anos_previsoes() {
		$ano = (int) wp_date( 'Y' );
		return array( $ano, $ano + 1 );
	}

	/** Ano das previsões. A partir de outubro, sugere o ano seguinte. */
	private static function campos_ano_previsoes() {
		$ano_atual = (int) wp_date( 'Y' );
		$sugerido  = (int) wp_date( 'n' ) >= 10 ? $ano_atual + 1 : $ano_atual;
		$escolhido = absint( self::valor( 'guiaastral_pv_ano' ) );
		?>
		<fieldset class="guiaastral-form ga-pessoa ga-ano-previsoes">
			<legend>Ano das previsões</legend>
			<p class="ga-campo">
				<label for="ga4-ano">Qual ano você quer conhecer?</label>
				<select id="ga4-ano" name="guiaastral_pv_ano" required>
					<?php foreach ( self::anos_previsoes() as $ano ) : ?>
					<option value="<?php echo esc_attr( $ano ); ?>" <?php selected( $escolhido ? $escolhido : $sugerido, $ano ); ?>><?php echo esc_html( $ano ); ?></option>
					<?php endforeach; ?>
				</select>
				<span class="ga-ajuda">As previsões vão de janeiro a dezembro do ano escolhido, com as datas de cada fase.</span>
			</p>
		</fieldset>
		<?php
	}

	// ---------- Validação e carrinho ----------

	/**
	 * Lê e valida os campos de uma pessoa.
	 *
	 * @return array{dados: ?array, erros: string[]}
	 */
	private static function ler_pessoa( $campo, $quem, $hora_obrigatoria = false ) {
		// $hora_obrigatoria: false, ou o nome do produto que precisa da hora (ex.: 'a Revolução Solar').
		$erros    = array();
		$nome     = self::valor( $campo . '_nome' );
		$data     = self::valor( $campo . '_data' );
		$hora     = self::valor( $campo . '_hora' );
		$sem_hora = ! $hora_obrigatoria && '1' === self::valor( $campo . '_sem_hora' );
		$cidade   = self::valor( $campo . '_cidade' );
		$geo_id   = absint( self::valor( $campo . '_geonames_id' ) );

		if ( '' === $nome ) {
			$erros[] = 'Informe o nome completo' . $quem . '.';
		}
		$dt = DateTime::createFromFormat( '!Y-m-d', $data );
		if ( ! $dt || $dt->format( 'Y-m-d' ) !== $data || $data < '1900-01-01' || $data > wp_date( 'Y-m-d' ) ) {
			$erros[] = 'Informe uma data de nascimento válida' . $quem . '.';
		}
		if ( $sem_hora ) {
			$hora = null;
		} elseif ( ! preg_match( '/^([01]\d|2[0-3]):[0-5]\d$/', $hora ) ) {
			$erros[] = $hora_obrigatoria
				? 'Informe a hora de nascimento: ela é necessária para calcular ' . $hora_obrigatoria . '.'
				: 'Informe a hora de nascimento' . $quem . ' ou marque “Não sei a hora do nascimento”.';
		}
		if ( ! $geo_id || '' === $cidade ) {
			$erros[] = 'Escolha a cidade de nascimento' . $quem . ' na lista de sugestões.';
		}
		return array(
			'dados' => $erros ? null : array(
				'nome'        => $nome,
				'data'        => $data,
				'hora'        => $hora,
				'cidade'      => $cidade,
				'geonames_id' => $geo_id,
			),
			'erros' => $erros,
		);
	}

	/**
	 * Lê e valida os campos enviados. Devolve o array de dados ou uma lista de erros.
	 * Na sinastria, os dados da pessoa 1 ficam no primeiro nível e os da pessoa 2 em 'pessoa2'.
	 * Na revolução solar, o ano e a cidade do aniversário ficam em 'revolucao'.
	 * Nas previsões do ano, o ano fica em 'previsoes'. No mapa do dinheiro, 'tipo' = 'dinheiro'.
	 *
	 * @param string|bool $tipo 'mapa', 'sinastria', 'revolucao', 'previsoes', 'dinheiro' ou 'sexualidade' (true = sinastria, por compatibilidade).
	 * @return array{dados: ?array, erros: string[]}
	 */
	public static function ler_formulario( $tipo = 'mapa' ) {
		if ( true === $tipo ) {
			$tipo = 'sinastria';
		} elseif ( ! $tipo ) {
			$tipo = 'mapa';
		}
		if ( 'tarot' === $tipo ) {
			return self::ler_tarot();
		}
		$sinastria = 'sinastria' === $tipo;
		$hora_obr  = array(
			'revolucao' => 'a Revolução Solar',
			'dinheiro'    => 'o Mapa do Dinheiro',
			'sexualidade' => 'o Mapa da Sexualidade',
		);
		$p1        = self::ler_pessoa( 'guiaastral', $sinastria ? ' da pessoa 1' : '', $hora_obr[ $tipo ] ?? false );
		$erros     = $p1['erros'];
		$dados     = $p1['dados'];
		if ( $sinastria ) {
			$p2    = self::ler_pessoa( 'guiaastral2', ' da pessoa 2' );
			$erros = array_merge( $erros, $p2['erros'] );
			if ( $dados && $p2['dados'] ) {
				$dados['tipo']    = 'sinastria';
				$dados['pessoa2'] = $p2['dados'];
			}
		} elseif ( 'revolucao' === $tipo ) {
			$ano    = absint( self::valor( 'guiaastral_rs_ano' ) );
			$cidade = self::valor( 'guiaastral_rs_cidade' );
			$geo_id = absint( self::valor( 'guiaastral_rs_geonames_id' ) );
			if ( ! in_array( $ano, self::anos_revolucao(), true ) ) {
				$erros[] = 'Escolha o ano do aniversário da Revolução Solar.';
			} elseif ( $dados && $ano <= (int) substr( $dados['data'], 0, 4 ) ) {
				$erros[] = 'O ano da Revolução Solar precisa ser depois do ano de nascimento.';
			}
			if ( ! $geo_id || '' === $cidade ) {
				$erros[] = 'Escolha na lista de sugestões a cidade onde você vai estar no aniversário.';
			}
			if ( $dados && ! $erros ) {
				$dados['tipo']      = 'revolucao';
				$dados['revolucao'] = array(
					'ano'         => $ano,
					'cidade'      => $cidade,
					'geonames_id' => $geo_id,
				);
			}
		}
		if ( 'previsoes' === $tipo ) {
			$ano = absint( self::valor( 'guiaastral_pv_ano' ) );
			if ( ! in_array( $ano, self::anos_previsoes(), true ) ) {
				$erros[] = 'Escolha o ano das previsões.';
			} elseif ( $dados && $ano <= (int) substr( $dados['data'], 0, 4 ) ) {
				$erros[] = 'O ano das previsões precisa ser depois do ano de nascimento.';
			}
			if ( $dados && ! $erros ) {
				$dados['tipo']      = 'previsoes';
				$dados['previsoes'] = array( 'ano' => $ano );
			}
		}
		if ( 'dinheiro' === $tipo && $dados ) {
			$dados['tipo'] = 'dinheiro';
		}
		if ( 'sexualidade' === $tipo ) {
			if ( '1' !== self::valor( 'guiaastral_maior_18' ) ) {
				$erros[] = 'O Mapa da Sexualidade é um conteúdo adulto: confirme que você tem 18 anos ou mais.';
			}
			if ( $dados && ! self::tem_18_anos( $dados['data'] ) ) {
				$erros[] = 'O Mapa da Sexualidade só pode ser feito para pessoas com 18 anos ou mais.';
			}
			if ( $dados && ! $erros ) {
				$dados['tipo']           = 'sexualidade';
				$dados['maior_de_idade'] = true;
			}
		}
		if ( '1' !== self::valor( 'guiaastral_autorizacao' ) ) {
			$erros[] = 'Confirme a autorização para uso dos dados de nascimento.';
		}
		return array(
			'dados' => $erros ? null : $dados,
			'erros' => $erros,
		);
	}

	/** Lê e valida os campos da tiragem de tarot. */
	private static function ler_tarot() {
		$erros    = array();
		$nome     = trim( self::valor( 'guiaastral_nome' ) );
		$tema     = self::valor( 'guiaastral_tema' );
		$pergunta = trim( preg_replace( '/\s+/u', ' ', self::valor( 'guiaastral_pergunta' ) ) );
		if ( '' === $nome ) {
			$erros[] = 'Informe o nome de quem vai receber a tiragem.';
		}
		if ( ! isset( self::temas_tarot()[ $tema ] ) ) {
			$erros[] = 'Escolha o tema da tiragem.';
		}
		if ( '1' !== self::valor( 'guiaastral_autorizacao' ) ) {
			$erros[] = 'Confirme a declaração para continuar.';
		}
		return array(
			'dados' => $erros ? null : array(
				'tipo'     => 'tarot',
				'nome'     => mb_substr( $nome, 0, 120 ),
				'tema'     => $tema,
				'pergunta' => mb_substr( $pergunta, 0, 200 ),
			),
			'erros' => $erros,
		);
	}

	public static function validar( $valido, $produto_id ) {
		if ( ! self::e_produto_de_mapa( $produto_id ) ) {
			return $valido;
		}
		$r = self::ler_formulario( self::tipo_do_produto( $produto_id ) );
		foreach ( $r['erros'] as $erro ) {
			wc_add_notice( $erro, 'error' );
		}
		return $valido && ! $r['erros'];
	}

	public static function dados_no_carrinho( $dados_item, $produto_id ) {
		if ( self::e_produto_de_mapa( $produto_id ) ) {
			$r = self::ler_formulario( self::tipo_do_produto( $produto_id ) );
			if ( $r['dados'] ) {
				$dados_item['guiaastral'] = $r['dados'];
			}
		}
		return $dados_item;
	}

	private static function nascimento_visivel( array $d ) {
		$data       = DateTime::createFromFormat( '!Y-m-d', $d['data'] );
		$nascimento = $data ? $data->format( 'd/m/Y' ) : $d['data'];
		return $nascimento . ( $d['hora'] ? ' às ' . $d['hora'] : ' (hora desconhecida)' );
	}

	/** Linhas mostradas no carrinho, no checkout e nos emails. */
	public static function linhas_visiveis( array $d ) {
		if ( self::e_sinastria( $d ) ) {
			$linhas = array();
			foreach ( array( 'Pessoa 1' => $d, 'Pessoa 2' => $d['pessoa2'] ) as $rotulo => $p ) {
				$linhas[ $rotulo ] = sprintf( '%s, %s, %s', $p['nome'], self::nascimento_visivel( $p ), $p['cidade'] );
			}
			return $linhas;
		}
		if ( self::e_revolucao( $d ) ) {
			return array(
				'Revolução Solar de' => $d['nome'],
				'Nascimento'         => self::nascimento_visivel( $d ) . ', ' . $d['cidade'],
				'Aniversário'        => sprintf( '%d, em %s', $d['revolucao']['ano'], $d['revolucao']['cidade'] ),
			);
		}
		if ( self::e_previsoes( $d ) ) {
			return array(
				'Previsões de' => $d['nome'],
				'Nascimento'   => self::nascimento_visivel( $d ) . ', ' . $d['cidade'],
				'Ano'          => (string) $d['previsoes']['ano'],
			);
		}
		if ( self::e_tarot( $d ) ) {
			$linhas = array(
				'Tiragem de Tarot de' => $d['nome'],
				'Tema'                => self::temas_tarot()[ $d['tema'] ] ?? $d['tema'],
			);
			if ( '' !== $d['pergunta'] ) {
				$linhas['Pergunta'] = $d['pergunta'];
			}
			return $linhas;
		}
		if ( self::e_sexualidade( $d ) ) {
			return array(
				'Mapa da Sexualidade de' => $d['nome'],
				'Nascimento'             => self::nascimento_visivel( $d ),
				'Cidade'                 => $d['cidade'],
			);
		}
		if ( self::e_dinheiro( $d ) ) {
			return array(
				'Mapa do Dinheiro de' => $d['nome'],
				'Nascimento'          => self::nascimento_visivel( $d ),
				'Cidade'              => $d['cidade'],
			);
		}
		return array(
			'Mapa de'    => $d['nome'],
			'Nascimento' => self::nascimento_visivel( $d ),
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
