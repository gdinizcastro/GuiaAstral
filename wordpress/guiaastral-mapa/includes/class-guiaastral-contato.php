<?php
/**
 * Página Contato: formulário (shortcode [guiaastral_contato]) que envia a mensagem para o
 * email de contato do GuiaAstral pelo mesmo caminho de email do resto do site (wp_mail).
 *
 * Proteção contra spam: campo-armadilha, tempo mínimo de preenchimento e limite por visitante.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Contato {

	const EMAIL_PADRAO = 'contato@guiaastral.shop';
	const POR_IP_HORA  = 3;

	public static function iniciar() {
		add_shortcode( 'guiaastral_contato', array( __CLASS__, 'shortcode' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'rota' ) );
		add_action( 'admin_init', array( __CLASS__, 'criar_pagina' ) );
	}

	public static function email_destino() {
		$email = apply_filters( 'guiaastral_email_contato', self::EMAIL_PADRAO );
		return is_email( $email ) ? $email : self::EMAIL_PADRAO;
	}

	private static function assuntos() {
		return array(
			'pedido'  => 'Dúvida sobre um pedido ou pagamento',
			'mapa'    => 'Não recebi o meu PDF',
			'produto' => 'Dúvida sobre os produtos',
			'parceria' => 'Parcerias e imprensa',
			'outro'   => 'Outro assunto',
		);
	}

	/** Cria a página /contato/ uma vez, se ainda não existir (o tema mostra o formulário nela). */
	public static function criar_pagina() {
		if ( get_option( 'guiaastral_pagina_contato' ) || ! current_user_can( 'manage_options' ) ) {
			return;
		}
		update_option( 'guiaastral_pagina_contato', 1 );
		if ( get_page_by_path( 'contato' ) ) {
			return;
		}
		wp_insert_post(
			array(
				'post_type'    => 'page',
				'post_status'  => 'publish',
				'post_title'   => 'Contato',
				'post_name'    => 'contato',
				'post_content' => '',
			)
		);
	}

	public static function shortcode() {
		wp_enqueue_style( 'guiaastral-contato', GUIAASTRAL_URL . 'assets/contato.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_script( 'guiaastral-contato', GUIAASTRAL_URL . 'assets/contato.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script( 'guiaastral-contato', 'GuiaAstralContato', array( 'urlEnvio' => rest_url( 'guiaastral/v1/contato' ) ) );

		$email       = self::email_destino();
		$privacidade = get_privacy_policy_url();
		ob_start();
		?>
		<div class="ga-contato">
			<aside class="ga-contato-info">
				<p class="ga-contato-sobre">Fale com a gente</p>
				<h2>Estamos aqui para ajudar</h2>
				<p>Dúvidas sobre um pedido, o seu PDF ou os nossos produtos? Escreva pelo formulário ou direto para o nosso email.</p>
				<p class="ga-contato-email">
					<span class="ga-contato-icone" aria-hidden="true">✉</span>
					<a href="mailto:<?php echo esc_attr( antispambot( $email ) ); ?>"><?php echo esc_html( antispambot( $email ) ); ?></a>
				</p>
				<p class="ga-contato-horario">
					<span class="ga-contato-icone" aria-hidden="true">☾</span>
					Atendimento em horário comercial, de segunda a sexta. Mensagens enviadas fora desse horário são respondidas no próximo dia útil.
				</p>
			</aside>

			<div class="ga-contato-cartao">
				<form class="ga-contato-form" id="ga-contato-form" novalidate>
					<div class="ga-contato-linha">
						<p class="ga-contato-campo">
							<label for="ga-c-nome">Seu nome</label>
							<input type="text" id="ga-c-nome" name="nome" maxlength="80" required autocomplete="name">
						</p>
						<p class="ga-contato-campo">
							<label for="ga-c-email">Seu email</label>
							<input type="email" id="ga-c-email" name="email" maxlength="120" required autocomplete="email" inputmode="email">
						</p>
					</div>
					<p class="ga-contato-campo">
						<label for="ga-c-assunto">Assunto</label>
						<select id="ga-c-assunto" name="assunto" required>
							<?php foreach ( self::assuntos() as $chave => $texto ) : ?>
								<option value="<?php echo esc_attr( $chave ); ?>"><?php echo esc_html( $texto ); ?></option>
							<?php endforeach; ?>
						</select>
					</p>
					<p class="ga-contato-campo">
						<label for="ga-c-msg">Sua mensagem</label>
						<textarea id="ga-c-msg" name="mensagem" rows="6" maxlength="3000" required placeholder="Conte como podemos ajudar. Se for sobre um pedido, informe o número dele."></textarea>
					</p>

					<p class="ga-armadilha" aria-hidden="true">
						<label for="ga-c-site">Não preencha este campo</label>
						<input type="text" id="ga-c-site" name="site" tabindex="-1" autocomplete="off">
					</p>

					<p class="ga-contato-opcao">
						<label><input type="checkbox" name="consentimento" value="1" required>
						<span>Concordo que o GuiaAstral use meus dados só para responder esta mensagem.
						<?php if ( $privacidade ) : ?>
							Veja a <a href="<?php echo esc_url( $privacidade ); ?>" target="_blank" rel="noopener">Política de Privacidade</a>.
						<?php endif; ?></span></label>
					</p>

					<p class="ga-contato-erro" id="ga-c-erro" role="alert" hidden></p>
					<p><button type="submit" class="ga-contato-botao" id="ga-c-enviar">Enviar mensagem</button></p>
				</form>

				<div class="ga-contato-ok" id="ga-c-ok" hidden tabindex="-1">
					<p class="ga-contato-ok-icone" aria-hidden="true">✦</p>
					<h3>Mensagem enviada!</h3>
					<p>Obrigado por escrever. Respondemos em horário comercial, no email que você informou. Se não vir a resposta, olhe também no spam.</p>
				</div>
			</div>
		</div>
		<?php
		// Sem quebras de linha entre as etiquetas: o WordPress transformaria cada uma em <br>.
		return preg_replace( '/>\s+</', '><', trim( ob_get_clean() ) );
	}

	// ---------- Envio ----------

	public static function rota() {
		register_rest_route(
			'guiaastral/v1',
			'/contato',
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
		if ( ! empty( $p['site'] ) || (int) ( $p['tempo'] ?? 0 ) < 3000 ) {
			return self::erro( 'Não foi possível processar o envio. Tente de novo.' );
		}

		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
		$chave = 'guiaastral_contato_' . substr( wp_hash( $ip ), 0, 20 );
		$vezes = (int) get_transient( $chave );
		if ( $vezes >= self::POR_IP_HORA ) {
			return self::erro( 'Você já enviou algumas mensagens agora há pouco. Tente de novo daqui a uma hora.', 429 );
		}

		$nome     = sanitize_text_field( (string) ( $p['nome'] ?? '' ) );
		$email    = sanitize_email( (string) ( $p['email'] ?? '' ) );
		$assuntos = self::assuntos();
		$chave_as = (string) ( $p['assunto'] ?? '' );
		$mensagem = sanitize_textarea_field( (string) ( $p['mensagem'] ?? '' ) );

		$erros = array();
		if ( '' === $nome ) {
			$erros[] = 'Informe o seu nome.';
		}
		if ( ! is_email( $email ) ) {
			$erros[] = 'Informe um email válido, para podermos responder.';
		}
		if ( ! isset( $assuntos[ $chave_as ] ) ) {
			$erros[] = 'Escolha o assunto.';
		}
		if ( mb_strlen( $mensagem ) < 10 ) {
			$erros[] = 'Escreva a sua mensagem.';
		}
		if ( mb_strlen( $mensagem ) > 3000 ) {
			$erros[] = 'A mensagem está longa demais (máximo de 3000 caracteres).';
		}
		if ( empty( $p['consentimento'] ) ) {
			$erros[] = 'Marque a caixa de autorização para enviar.';
		}
		if ( $erros ) {
			return self::erro( implode( ' ', array_unique( $erros ) ), 422 );
		}

		set_transient( $chave, $vezes + 1, HOUR_IN_SECONDS );

		$assunto = sprintf( '[Contato do site] %s – %s', $assuntos[ $chave_as ], $nome );
		$corpo   = sprintf(
			"Nome: %s\nEmail: %s\nAssunto: %s\n\nMensagem:\n%s\n\n--\nEnviado pelo formulário de contato de %s",
			$nome,
			$email,
			$assuntos[ $chave_as ],
			$mensagem,
			home_url( '/contato/' )
		);
		$cabecalhos = array(
			'Content-Type: text/plain; charset=UTF-8',
			'Reply-To: ' . str_replace( array( '"', ',', '<', '>' ), '', $nome ) . ' <' . $email . '>',
		);
		if ( ! wp_mail( self::email_destino(), $assunto, $corpo, $cabecalhos ) ) {
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->warning( 'Contato: o email não foi enviado.', array( 'source' => 'guiaastral' ) );
			}
			return self::erro( 'Não conseguimos enviar agora. Tente de novo em alguns minutos ou escreva direto para ' . self::email_destino() . '.', 503 );
		}
		return new WP_REST_Response( array( 'ok' => true ), 200 );
	}
}
