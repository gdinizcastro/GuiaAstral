<?php
/**
 * Mapa astral grátis: formulário (shortcode [guiaastral_mapa_gratis]) que mostra um
 * resumo (Sol, Lua e Ascendente) em troca do email ou WhatsApp da pessoa.
 *
 * O navegador envia os dados para a rota REST /wp-json/guiaastral/v1/mapa-gratis deste site.
 * O WordPress confere limites (anti-abuso) e repassa ao serviço de mapas, assinando a
 * chamada com o segredo, que nunca vai para o navegador.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Gratis {

	const POR_IP_HORA = 5;

	public static function iniciar() {
		add_shortcode( 'guiaastral_mapa_gratis', array( __CLASS__, 'shortcode' ) );
		add_shortcode( 'guiaastral_mapa_gratis_resultado', array( __CLASS__, 'shortcode_resultado' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'rota' ) );
		// Criou ou mudou uma página: procura de novo a página de resultado.
		add_action(
			'save_post_page',
			function () {
				delete_transient( 'guiaastral_pagina_resultado' );
			}
		);
	}

	/** Produto oferecido depois do resumo: o primeiro marcado como mapa astral. */
	private static function oferta() {
		$ids = GuiaAstral_Config::produtos();
		// Produtos marcados pela caixa "Produto de mapa astral" (editor antigo) também valem.
		$ids = array_merge(
			$ids,
			wc_get_products(
				array(
					'status'     => 'publish',
					'limit'      => 5,
					'return'     => 'ids',
					'meta_key'   => GuiaAstral_Formulario::META_PRODUTO, // phpcs:ignore WordPress.DB.SlowDBQuery
					'meta_value' => 'yes', // phpcs:ignore WordPress.DB.SlowDBQuery
				)
			)
		);
		foreach ( $ids as $id ) {
			$produto = wc_get_product( $id );
			if ( $produto && 'publish' === $produto->get_status() ) {
				return array(
					'url'   => $produto->get_permalink(),
					'nome'  => $produto->get_name(),
					'preco' => html_entity_decode( wp_strip_all_tags( wc_price( wc_get_price_to_display( $produto ) ) ), ENT_QUOTES, 'UTF-8' ),
				);
			}
		}
		return null;
	}

	/**
	 * Endereço da página de resultado: a primeira página publicada que tem o shortcode
	 * [guiaastral_mapa_gratis_resultado]. Vazio = mostrar o resultado no próprio formulário.
	 */
	public static function url_pagina_resultado() {
		$id = get_transient( 'guiaastral_pagina_resultado' );
		if ( false === $id ) {
			$paginas = get_posts(
				array(
					'post_type'   => 'page',
					'post_status' => 'publish',
					'numberposts' => 1,
					'fields'      => 'ids',
					's'           => 'guiaastral_mapa_gratis_resultado',
				)
			);
			$id = $paginas ? (int) $paginas[0] : 0;
			set_transient( 'guiaastral_pagina_resultado', $id, HOUR_IN_SECONDS );
		}
		return $id ? (string) get_permalink( $id ) : '';
	}

	private static function carregar_arquivos( $com_formulario ) {
		wp_enqueue_style( 'guiaastral-formulario', GUIAASTRAL_URL . 'assets/formulario.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_style( 'guiaastral-gratis', GUIAASTRAL_URL . 'assets/gratis.css', array( 'guiaastral-formulario' ), GUIAASTRAL_VERSAO );
		$dependencias = array();
		if ( $com_formulario ) {
			wp_enqueue_script( 'guiaastral-formulario', GUIAASTRAL_URL . 'assets/formulario.js', array(), GUIAASTRAL_VERSAO, true );
			wp_localize_script(
				'guiaastral-formulario',
				'GuiaAstral',
				array( 'urlCidades' => GuiaAstral_Config::url_servico() . '/cidades' )
			);
			$dependencias[] = 'guiaastral-formulario';
		}
		wp_enqueue_script( 'guiaastral-gratis', GUIAASTRAL_URL . 'assets/gratis.js', $dependencias, GUIAASTRAL_VERSAO, true );
		wp_localize_script(
			'guiaastral-gratis',
			'GuiaAstralGratis',
			array(
				'urlEnvio'     => rest_url( 'guiaastral/v1/mapa-gratis' ),
				'urlResultado' => self::$url_resultado,
				'oferta'       => self::oferta(),
			)
		);
	}

	private static $url_resultado = '';

	// ---------- Página de resultado ----------

	public static function shortcode_resultado() {
		self::carregar_arquivos( false );
		ob_start();
		?>
		<div class="guiaastral-resultado-pagina" id="ga-resultado-pagina">
			<p class="ga-carregando">Carregando o seu mapa…</p>
			<noscript><p>Para ver o seu mapa, ative o JavaScript do navegador.</p></noscript>
		</div>
		<?php
		return ob_get_clean();
	}

	// ---------- Formulário ----------

	/**
	 * [guiaastral_mapa_gratis] ou [guiaastral_mapa_gratis resultado="/mapa-astral-gratis/resultado/"].
	 * Sem o atributo, usa a página que tem [guiaastral_mapa_gratis_resultado]; se não houver, mostra no lugar do formulário.
	 */
	public static function shortcode( $atributos = array() ) {
		$atributos = shortcode_atts( array( 'resultado' => '' ), (array) $atributos, 'guiaastral_mapa_gratis' );
		self::$url_resultado = '' !== $atributos['resultado'] ? esc_url_raw( home_url( $atributos['resultado'] ) ) : self::url_pagina_resultado();
		if ( preg_match( '#^https?://#', $atributos['resultado'] ) ) {
			self::$url_resultado = esc_url_raw( $atributos['resultado'] );
		}
		self::carregar_arquivos( true );

		$hoje        = wp_date( 'Y-m-d' );
		$privacidade = get_privacy_policy_url();
		ob_start();
		?>
		<div class="guiaastral-gratis">
			<form class="guiaastral-form ga-form-gratis" id="ga-form-gratis" novalidate>
				<p class="ga-campo">
					<label for="ga-nome">Seu nome</label>
					<input type="text" id="ga-nome" name="nome" maxlength="80" required autocomplete="given-name">
				</p>

				<div class="ga-linha">
					<p class="ga-campo">
						<label for="ga-data">Data de nascimento</label>
						<input type="date" id="ga-data" name="data" min="1900-01-01" max="<?php echo esc_attr( $hoje ); ?>" required>
					</p>
					<p class="ga-campo">
						<label for="ga-hora">Hora de nascimento</label>
						<input type="time" id="ga-hora" name="hora">
					</p>
				</div>
				<p class="ga-opcao">
					<label><input type="checkbox" id="ga-sem-hora" name="sem_hora" value="1"> Não sei a hora do nascimento</label>
					<span class="ga-ajuda" id="ga-aviso-hora" hidden>Sem a hora, não dá para calcular o Ascendente. Você ainda vê o Sol e a Lua.</span>
				</p>

				<div class="ga-campo ga-cidade">
					<label for="ga-cidade">Cidade de nascimento</label>
					<input type="text" id="ga-cidade" name="cidade" required autocomplete="off" placeholder="Digite e escolha na lista"
						role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ga-sugestoes">
					<input type="hidden" id="ga-geonames-id" name="geonames_id" value="">
					<ul id="ga-sugestoes" class="ga-sugestoes" role="listbox" hidden></ul>
				</div>

				<p class="ga-campo-titulo">Para onde enviamos o seu resultado? <span>(preencha pelo menos um)</span></p>
				<div class="ga-linha">
					<p class="ga-campo">
						<label for="ga-email">Email</label>
						<input type="email" id="ga-email" name="email" maxlength="120" autocomplete="email" inputmode="email">
					</p>
					<p class="ga-campo">
						<label for="ga-whatsapp">WhatsApp (com DDD)</label>
						<input type="tel" id="ga-whatsapp" name="whatsapp" maxlength="20" autocomplete="tel" inputmode="tel" placeholder="(11) 91234-5678">
					</p>
				</div>

				<p class="ga-armadilha" aria-hidden="true">
					<label for="ga-site">Não preencha este campo</label>
					<input type="text" id="ga-site" name="site" tabindex="-1" autocomplete="off">
				</p>

				<p class="ga-opcao">
					<label><input type="checkbox" name="consentimento" value="1" required>
					<span>Tenho 18 anos ou mais e quero receber meu resultado e novidades do GuiaAstral por email ou WhatsApp. Posso cancelar quando quiser.
					<?php if ( $privacidade ) : ?>
						Veja a <a href="<?php echo esc_url( $privacidade ); ?>" target="_blank" rel="noopener">Política de Privacidade</a>.
					<?php endif; ?></span></label>
				</p>

				<p class="ga-erro" id="ga-erro" role="alert" hidden></p>
				<p><button type="submit" class="wp-element-button ga-botao" id="ga-enviar">Ver meu mapa grátis</button></p>
			</form>

			<div class="ga-resultado" id="ga-resultado" hidden tabindex="-1"></div>
		</div>
		<?php
		return ob_get_clean();
	}

	// ---------- Envio ----------

	public static function rota() {
		register_rest_route(
			'guiaastral/v1',
			'/mapa-gratis',
			array(
				'methods'             => 'POST',
				'callback'            => array( __CLASS__, 'receber' ),
				'permission_callback' => '__return_true', // aberto a visitantes; protegido por limites abaixo
			)
		);
	}

	private static function erro( $mensagem, $codigo = 400 ) {
		return new WP_REST_Response( array( 'mensagem' => $mensagem ), $codigo );
	}

	/** Deixa só os dígitos e põe o 55 do Brasil quando a pessoa digitou só DDD + número. */
	public static function normalizar_whatsapp( $texto ) {
		$digitos = preg_replace( '/\D+/', '', (string) $texto );
		$digitos = ltrim( $digitos, '0' );
		if ( strlen( $digitos ) === 10 || strlen( $digitos ) === 11 ) {
			$digitos = '55' . $digitos;
		}
		return $digitos;
	}

	public static function receber( WP_REST_Request $pedido ) {
		$p = $pedido->get_json_params();
		if ( ! is_array( $p ) ) {
			return self::erro( 'Envio inválido.' );
		}

		// Robôs: campo-armadilha preenchido ou envio rápido demais.
		if ( ! empty( $p['site'] ) || (int) ( $p['tempo'] ?? 0 ) < 3000 ) {
			return self::erro( 'Não foi possível processar o envio. Tente de novo.' );
		}

		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
		$chave = 'guiaastral_gratis_' . substr( wp_hash( $ip ), 0, 20 );
		$vezes = (int) get_transient( $chave );
		if ( $vezes >= self::POR_IP_HORA ) {
			return self::erro( 'Você já fez vários mapas agora há pouco. Tente de novo daqui a uma hora.', 429 );
		}

		$nome     = sanitize_text_field( (string) ( $p['nome'] ?? '' ) );
		$data     = sanitize_text_field( (string) ( $p['data'] ?? '' ) );
		$sem_hora = ! empty( $p['sem_hora'] );
		$hora     = $sem_hora ? null : sanitize_text_field( (string) ( $p['hora'] ?? '' ) );
		$geo_id   = absint( $p['geonames_id'] ?? 0 );
		$email    = sanitize_email( (string) ( $p['email'] ?? '' ) );
		$whatsapp = self::normalizar_whatsapp( $p['whatsapp'] ?? '' );

		$erros = array();
		if ( '' === $nome ) {
			$erros[] = 'Informe o seu nome.';
		}
		$dt = DateTime::createFromFormat( '!Y-m-d', $data );
		if ( ! $dt || $dt->format( 'Y-m-d' ) !== $data || $data < '1900-01-01' || $data > wp_date( 'Y-m-d' ) ) {
			$erros[] = 'Informe uma data de nascimento válida.';
		}
		if ( ! $sem_hora && ! preg_match( '/^([01]\d|2[0-3]):[0-5]\d$/', (string) $hora ) ) {
			$erros[] = 'Informe a hora de nascimento ou marque “Não sei a hora do nascimento”.';
		}
		if ( ! $geo_id ) {
			$erros[] = 'Escolha a cidade de nascimento na lista de sugestões.';
		}
		if ( '' !== (string) ( $p['email'] ?? '' ) && ! is_email( $email ) ) {
			$erros[] = 'O email parece incompleto. Confira, por favor.';
		}
		if ( '' !== (string) ( $p['whatsapp'] ?? '' ) && ! preg_match( '/^\d{12,15}$/', $whatsapp ) ) {
			$erros[] = 'O WhatsApp parece incompleto. Use DDD + número, por exemplo (11) 91234-5678.';
		}
		if ( ! is_email( $email ) && ! preg_match( '/^\d{12,15}$/', $whatsapp ) ) {
			$erros[] = 'Informe um email ou um WhatsApp para receber o resultado.';
		}
		if ( empty( $p['consentimento'] ) ) {
			$erros[] = 'Marque a caixa de autorização para ver o seu mapa.';
		}
		if ( $erros ) {
			return self::erro( implode( ' ', array_unique( $erros ) ), 422 );
		}

		set_transient( $chave, $vezes + 1, HOUR_IN_SECONDS );

		$oferta   = self::oferta();
		$resposta = GuiaAstral_Cliente::chamar(
			'POST',
			'/gratis',
			array(
				'nome'            => $nome,
				'data_nascimento' => $data,
				'hora_nascimento' => $hora,
				'geonames_id'     => $geo_id,
				'email'           => is_email( $email ) ? $email : null,
				'whatsapp'        => preg_match( '/^\d{12,15}$/', $whatsapp ) ? $whatsapp : null,
				'consentimento'   => true,
				'url_oferta'      => $oferta && 0 === strpos( $oferta['url'], 'https://' ) ? $oferta['url'] : null,
			),
			40
		);

		if ( ! $resposta['ok'] ) {
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->warning( 'Mapa grátis: ' . $resposta['mensagem'], array( 'source' => 'guiaastral' ) );
			}
			if ( 429 === $resposta['codigo'] ) {
				return self::erro( 'Muita gente pedindo o mapa grátis agora. Tente de novo em alguns minutos.', 503 );
			}
			if ( 422 === $resposta['codigo'] ) {
				return self::erro( 'Confira os dados de nascimento e tente de novo.', 422 );
			}
			return self::erro( 'Não conseguimos calcular o seu mapa agora. Tente de novo em alguns minutos.', 503 );
		}

		$resumo = json_decode( $resposta['corpo'], true );
		if ( ! is_array( $resumo ) ) {
			return self::erro( 'Não conseguimos calcular o seu mapa agora. Tente de novo em alguns minutos.', 503 );
		}
		$resumo['email_enviado'] = is_email( $email ) ? true : false;
		return new WP_REST_Response( $resumo, 200 );
	}
}
