<?php
/**
 * Receba todo dia: formulário (shortcode [guiaastral_receba]) em que a pessoa informa nome,
 * email e signo para receber o horóscopo por email todo dia de manhã.
 *
 * O navegador envia para /wp-json/guiaastral/v1/receba-todo-dia. O WordPress confere os dados e
 * os limites anti-abuso e repassa ao serviço de mapas (assinado), que guarda a inscrição,
 * manda o email de boas-vindas e faz o envio diário. O cancelamento é um link em cada email.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Receba {

	const POR_IP_HORA   = 5;
	const OPCAO_PAGINA  = 'guiaastral_pagina_receba';

	public static function iniciar() {
		add_shortcode( 'guiaastral_receba', array( __CLASS__, 'shortcode' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'rota' ) );
		add_action( 'admin_init', array( __CLASS__, 'criar_pagina' ) );
	}

	/** Cria a página /receba-todo-dia/ uma vez. */
	public static function criar_pagina() {
		if ( get_option( self::OPCAO_PAGINA ) || ! current_user_can( 'publish_pages' ) ) {
			return;
		}
		update_option( self::OPCAO_PAGINA, 1 );
		if ( get_page_by_path( 'receba-todo-dia' ) ) {
			return;
		}
		wp_insert_post(
			array(
				'post_type'    => 'page',
				'post_status'  => 'publish',
				'post_title'   => 'Receba todo dia',
				'post_name'    => 'receba-todo-dia',
				'post_content' => "<!-- wp:paragraph -->\n<p>Escolha o seu signo e receba o horóscopo do dia no seu e-mail, toda manhã, de graça. Com previsão de amor e trabalho, conselho do dia, número da sorte e a fase da Lua.</p>\n<!-- /wp:paragraph -->\n\n<!-- wp:shortcode -->\n[guiaastral_receba]\n<!-- /wp:shortcode -->",
			)
		);
	}

	public static function shortcode() {
		wp_enqueue_style( 'guiaastral-formulario', GUIAASTRAL_URL . 'assets/formulario.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_style( 'guiaastral-gratis', GUIAASTRAL_URL . 'assets/gratis.css', array( 'guiaastral-formulario' ), GUIAASTRAL_VERSAO );
		wp_enqueue_script( 'guiaastral-receba', GUIAASTRAL_URL . 'assets/receba.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script( 'guiaastral-receba', 'GuiaAstralReceba', array( 'urlEnvio' => rest_url( 'guiaastral/v1/receba-todo-dia' ) ) );

		$privacidade = get_privacy_policy_url();
		ob_start();
		?>
		<div class="guiaastral-gratis">
			<form class="guiaastral-form ga-form-gratis" id="ga-form-receba" novalidate>
				<p class="ga-campo">
					<label for="ga-r-nome">Seu nome</label>
					<input type="text" id="ga-r-nome" name="nome" maxlength="80" required autocomplete="given-name">
				</p>
				<p class="ga-campo">
					<label for="ga-r-email">Seu e-mail</label>
					<input type="email" id="ga-r-email" name="email" maxlength="120" required autocomplete="email" inputmode="email">
				</p>
				<p class="ga-campo">
					<label for="ga-r-signo">Seu signo</label>
					<select id="ga-r-signo" name="signo" required>
						<option value="">Escolha o seu signo</option>
						<?php foreach ( GuiaAstral_Diario::SIGNOS as $chave => $info ) : ?>
							<option value="<?php echo esc_attr( $chave ); ?>"><?php echo esc_html( $info[1] . ' ' . $info[0] . ' (' . $info[2] . ')' ); ?></option>
						<?php endforeach; ?>
					</select>
				</p>

				<p class="ga-armadilha" aria-hidden="true">
					<label for="ga-r-site">Não preencha este campo</label>
					<input type="text" id="ga-r-site" name="site" tabindex="-1" autocomplete="off">
				</p>

				<p class="ga-opcao">
					<label><input type="checkbox" name="consentimento" value="1" required>
					<span>Quero receber o horóscopo diário do GuiaAstral por e-mail. Posso cancelar quando quiser, com um clique, pelo link no fim de cada e-mail.
					<?php if ( $privacidade ) : ?>
						Veja a <a href="<?php echo esc_url( $privacidade ); ?>" target="_blank" rel="noopener">Política de Privacidade</a>.
					<?php endif; ?></span></label>
				</p>

				<p class="ga-erro" id="ga-r-erro" role="alert" hidden></p>
				<p><button type="submit" class="wp-element-button ga-botao" id="ga-r-enviar">Quero receber todo dia</button></p>
			</form>
			<div class="ga-resultado" id="ga-r-ok" hidden tabindex="-1">
				<h2>Tudo certo!</h2>
				<p>Enviamos o horóscopo de hoje para o seu e-mail e, a partir de amanhã, ele chega toda manhã. Se não encontrar, olhe no spam ou em Promoções.</p>
			</div>
		</div>
		<?php
		return ob_get_clean();
	}

	public static function rota() {
		register_rest_route(
			'guiaastral/v1',
			'/receba-todo-dia',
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

	public static function receber( WP_REST_Request $pedido ) {
		$p = $pedido->get_json_params();
		if ( ! is_array( $p ) ) {
			return self::erro( 'Envio inválido.' );
		}
		if ( ! empty( $p['site'] ) || (int) ( $p['tempo'] ?? 0 ) < 2000 ) {
			return self::erro( 'Não foi possível processar o envio. Tente de novo.' );
		}

		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
		$chave = 'guiaastral_receba_' . substr( wp_hash( $ip ), 0, 20 );
		$vezes = (int) get_transient( $chave );
		if ( $vezes >= self::POR_IP_HORA ) {
			return self::erro( 'Você já tentou várias vezes agora há pouco. Tente de novo daqui a uma hora.', 429 );
		}

		$nome  = sanitize_text_field( (string) ( $p['nome'] ?? '' ) );
		$email = sanitize_email( (string) ( $p['email'] ?? '' ) );
		$signo = sanitize_key( (string) ( $p['signo'] ?? '' ) );

		$erros = array();
		if ( '' === $nome ) {
			$erros[] = 'Informe o seu nome.';
		}
		if ( ! is_email( $email ) ) {
			$erros[] = 'O e-mail parece incompleto. Confira, por favor.';
		}
		if ( ! isset( GuiaAstral_Diario::SIGNOS[ $signo ] ) ) {
			$erros[] = 'Escolha o seu signo.';
		}
		if ( empty( $p['consentimento'] ) ) {
			$erros[] = 'Marque a caixa de autorização para receber o horóscopo.';
		}
		if ( $erros ) {
			return self::erro( implode( ' ', $erros ), 422 );
		}

		set_transient( $chave, $vezes + 1, HOUR_IN_SECONDS );

		$r = GuiaAstral_Cliente::chamar(
			'POST',
			'/diario/inscrever',
			array(
				'nome'          => $nome,
				'email'         => $email,
				'signo'         => $signo,
				'consentimento' => true,
			)
		);
		if ( ! $r['ok'] ) {
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->warning( 'Receba todo dia: ' . $r['mensagem'], array( 'source' => 'guiaastral' ) );
			}
			if ( 422 === $r['codigo'] ) {
				return self::erro( 'Confira o nome, o e-mail e o signo e tente de novo.', 422 );
			}
			return self::erro( 'Não conseguimos fazer a sua inscrição agora. Tente de novo em alguns minutos.', 503 );
		}
		return new WP_REST_Response( array( 'ok' => true ), 200 );
	}
}
