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
		add_action( 'admin_menu', array( __CLASS__, 'menu' ), 61 );
		add_action( 'admin_post_guiaastral_teste_diario', array( __CLASS__, 'enviar_teste' ) );
	}

	// ---------------------------------------------------------------- E-mail de teste (painel)

	public static function menu() {
		add_submenu_page( 'woocommerce', 'Receba todo dia', 'Receba todo dia', 'manage_woocommerce', 'guiaastral-receba', array( __CLASS__, 'pagina_teste' ) );
	}

	public static function pagina_teste() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			return;
		}
		$aviso = isset( $_GET['resultado'] ) ? sanitize_key( wp_unslash( $_GET['resultado'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		$msg   = isset( $_GET['msg'] ) ? sanitize_text_field( wp_unslash( $_GET['msg'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		$user  = wp_get_current_user();
		?>
		<div class="wrap">
			<h1>Receba todo dia: e-mail de teste</h1>
			<?php if ( 'ok' === $aviso ) : ?>
				<div class="notice notice-success"><p>E-mail de teste enviado. Confira a caixa de entrada (e o spam) em alguns segundos.</p></div>
			<?php elseif ( 'erro' === $aviso ) : ?>
				<div class="notice notice-error"><p>Não foi possível enviar: <?php echo esc_html( $msg ); ?></p></div>
			<?php endif; ?>
			<p>Envia agora o e-mail do horóscopo de hoje para o endereço abaixo, igual ao que os inscritos recebem. Ninguém é inscrito por causa do teste.</p>
			<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>">
				<input type="hidden" name="action" value="guiaastral_teste_diario">
				<?php wp_nonce_field( 'guiaastral_teste_diario' ); ?>
				<table class="form-table" role="presentation">
					<tr><th scope="row"><label for="ga-t-email">Enviar para</label></th>
						<td><input type="email" id="ga-t-email" name="email" class="regular-text" required value="<?php echo esc_attr( $user->user_email ); ?>"></td></tr>
					<tr><th scope="row"><label for="ga-t-signo">Signo</label></th>
						<td><select id="ga-t-signo" name="signo">
							<?php foreach ( GuiaAstral_Diario::SIGNOS as $chave => $info ) : ?>
								<option value="<?php echo esc_attr( $chave ); ?>"><?php echo esc_html( $info[1] . ' ' . $info[0] ); ?></option>
							<?php endforeach; ?>
						</select></td></tr>
				</table>
				<?php submit_button( 'Enviar e-mail de teste' ); ?>
			</form>
		</div>
		<?php
	}

	public static function enviar_teste() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			wp_die( 'Sem permissão.' );
		}
		check_admin_referer( 'guiaastral_teste_diario' );
		$email = isset( $_POST['email'] ) ? sanitize_email( wp_unslash( $_POST['email'] ) ) : '';
		$signo = isset( $_POST['signo'] ) ? sanitize_key( wp_unslash( $_POST['signo'] ) ) : '';
		$args  = array( 'page' => 'guiaastral-receba' );
		if ( ! is_email( $email ) || ! isset( GuiaAstral_Diario::SIGNOS[ $signo ] ) ) {
			$args['resultado'] = 'erro';
			$args['msg']       = 'e-mail ou signo inválido.';
		} else {
			$r = GuiaAstral_Cliente::chamar( 'POST', '/diario/teste', array( 'email' => $email, 'nome' => wp_get_current_user()->display_name, 'signo' => $signo ), 40 );
			if ( $r['ok'] ) {
				$args['resultado'] = 'ok';
			} else {
				$args['resultado'] = 'erro';
				$args['msg']       = $r['mensagem'];
			}
		}
		wp_safe_redirect( add_query_arg( $args, admin_url( 'admin.php' ) ) );
		exit;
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
		wp_enqueue_style( 'guiaastral-receba', GUIAASTRAL_URL . 'assets/receba.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_script( 'guiaastral-receba', GUIAASTRAL_URL . 'assets/receba.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script( 'guiaastral-receba', 'GuiaAstralReceba', array( 'urlEnvio' => rest_url( 'guiaastral/v1/receba-todo-dia' ) ) );

		$privacidade = get_privacy_policy_url();
		ob_start();
		?>
		<div class="ga-rd">
			<aside class="ga-rd-info">
				<p class="ga-rd-sobre">Receba todo dia</p>
				<h2>O seu horóscopo, toda manhã no seu e-mail</h2>
				<p>Escolha o seu signo e receba, de graça, o que o céu reserva para o seu dia.</p>
				<ul class="ga-rd-lista">
					<li><span aria-hidden="true">♥</span> Previsão de amor e de trabalho</li>
					<li><span aria-hidden="true">✦</span> Conselho do dia, número da sorte e cor</li>
					<li><span aria-hidden="true">☾</span> Fase e signo da Lua, com a reflexão do dia</li>
					<li><span aria-hidden="true">✉</span> Chega todo dia de manhã, e você cancela com um clique</li>
				</ul>
			</aside>

			<div class="ga-rd-cartao">
				<form class="ga-rd-form" id="ga-form-receba" novalidate>
					<div class="ga-rd-linha">
						<p class="ga-rd-campo">
							<label for="ga-r-nome">Seu nome</label>
							<input type="text" id="ga-r-nome" name="nome" maxlength="80" required autocomplete="given-name" placeholder="Como podemos te chamar?">
						</p>
						<p class="ga-rd-campo">
							<label for="ga-r-email">Seu e-mail</label>
							<input type="email" id="ga-r-email" name="email" maxlength="120" required autocomplete="email" inputmode="email" placeholder="voce@email.com">
						</p>
					</div>

					<fieldset class="ga-rd-signos">
						<legend>Qual é o seu signo?</legend>
						<div class="ga-rd-grade">
							<?php foreach ( GuiaAstral_Diario::SIGNOS as $chave => $info ) : ?>
								<label class="ga-rd-signo">
									<input type="radio" name="signo" value="<?php echo esc_attr( $chave ); ?>" required>
									<span class="ga-rd-signo-cartao">
										<span class="ga-rd-simbolo" aria-hidden="true"><?php echo esc_html( $info[1] ); ?></span>
										<span class="ga-rd-nome"><?php echo esc_html( $info[0] ); ?></span>
										<span class="ga-rd-datas"><?php echo esc_html( $info[2] ); ?></span>
									</span>
								</label>
							<?php endforeach; ?>
						</div>
					</fieldset>

					<p class="ga-armadilha" aria-hidden="true">
						<label for="ga-r-site">Não preencha este campo</label>
						<input type="text" id="ga-r-site" name="site" tabindex="-1" autocomplete="off">
					</p>

					<p class="ga-rd-opcao">
						<label><input type="checkbox" name="consentimento" value="1" required>
						<span>Quero receber o horóscopo diário do GuiaAstral por e-mail. Posso cancelar quando quiser, com um clique, pelo link no fim de cada e-mail.
						<?php if ( $privacidade ) : ?>
							Veja a <a href="<?php echo esc_url( $privacidade ); ?>" target="_blank" rel="noopener">Política de Privacidade</a>.
						<?php endif; ?></span></label>
					</p>

					<p class="ga-rd-erro" id="ga-r-erro" role="alert" hidden></p>
					<button type="submit" class="ga-rd-botao" id="ga-r-enviar">Quero receber todo dia</button>
				</form>

				<div class="ga-rd-ok" id="ga-r-ok" hidden tabindex="-1">
					<p class="ga-rd-ok-icone" aria-hidden="true">✦</p>
					<h3>Tudo certo!</h3>
					<p>Enviamos o horóscopo de hoje para o seu e-mail e, a partir de amanhã, ele chega toda manhã. Se não encontrar, olhe no spam ou em Promoções.</p>
				</div>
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
