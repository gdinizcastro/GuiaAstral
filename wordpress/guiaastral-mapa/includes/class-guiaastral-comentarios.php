<?php
/**
 * Blog: comentários com moderação e proteção contra spam, e a página /blog/.
 *
 * Proteção: todo comentário fica aguardando aprovação; campo-armadilha invisível; tempo mínimo
 * de preenchimento; limite por visitante; no máximo 1 link; sem comentários em páginas e produtos.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Comentarios {

	const TEMPO_MINIMO = 4;
	const POR_IP_10MIN = 3;

	public static function iniciar() {
		add_action( 'admin_init', array( __CLASS__, 'configurar_uma_vez' ) );
		add_filter( 'comments_open', array( __CLASS__, 'so_nos_artigos' ), 20, 2 );
		add_filter( 'comment_form_submit_field', array( __CLASS__, 'campos_ocultos' ) );
		add_filter( 'preprocess_comment', array( __CLASS__, 'verificar' ) );
	}

	/** Ajustes de comentários e criação da página Blog, uma única vez. */
	public static function configurar_uma_vez() {
		if ( get_option( 'guiaastral_comentarios_conf' ) || ! current_user_can( 'manage_options' ) ) {
			return;
		}
		update_option( 'guiaastral_comentarios_conf', 1 );

		update_option( 'comment_moderation', 1 );      // todo comentário espera aprovação.
		update_option( 'comment_max_links', 1 );       // mais de 1 link já é suspeito.
		update_option( 'require_name_email', 1 );
		update_option( 'comments_notify', 1 );         // avisa o administrador por email.
		update_option( 'moderation_notify', 1 );
		update_option( 'default_ping_status', 'closed' );
		update_option( 'default_comment_status', 'open' );
		update_option( 'close_comments_for_old_posts', 0 );

		// Artigos que já existem (importados) com comentários fechados passam a aceitar comentários.
		global $wpdb;
		$wpdb->query( "UPDATE {$wpdb->posts} SET comment_status = 'open' WHERE post_type = 'post' AND comment_status = 'closed'" ); // phpcs:ignore WordPress.DB

		if ( ! get_page_by_path( 'blog' ) ) {
			wp_insert_post(
				array(
					'post_type'    => 'page',
					'post_status'  => 'publish',
					'post_title'   => 'Blog',
					'post_name'    => 'blog',
					'post_content' => '',
				)
			);
		}
	}

	/** Comentários só nos artigos do blog (não em páginas nem em produtos). */
	public static function so_nos_artigos( $aberto, $post_id ) {
		return ( $aberto && 'post' === get_post_type( $post_id ) ) ? true : false;
	}

	private static function assinatura( $t ) {
		return hash_hmac( 'sha256', 'ga-cmt-' . $t, wp_salt( 'auth' ) );
	}

	/** Campo-armadilha (invisível) e carimbo de hora assinado. */
	public static function campos_ocultos( $html ) {
		$t = time();
		return $html
			. '<p class="ga-cmt-extra" aria-hidden="true"><label>Não preencha este campo <input type="text" name="ga_site" value="" tabindex="-1" autocomplete="off"></label></p>'
			. '<input type="hidden" name="ga_t" value="' . esc_attr( $t . '.' . self::assinatura( $t ) ) . '">';
	}

	private static function bloquear( $msg ) {
		wp_die( esc_html( $msg ), 'Comentário não enviado', array( 'response' => 403, 'back_link' => true ) );
	}

	public static function verificar( $dados ) {
		// Tipo diferente de comentário (pingback etc.) ou administrador logado: segue normal.
		if ( ! empty( $dados['comment_type'] ) && 'comment' !== $dados['comment_type'] ) {
			return $dados;
		}
		if ( current_user_can( 'moderate_comments' ) ) {
			return $dados;
		}
		if ( ! empty( $_POST['ga_site'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
			self::bloquear( 'Não foi possível enviar o comentário.' );
		}
		$token = isset( $_POST['ga_t'] ) ? sanitize_text_field( wp_unslash( $_POST['ga_t'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		$partes = explode( '.', $token );
		if ( 2 !== count( $partes ) || ! ctype_digit( $partes[0] ) || ! hash_equals( self::assinatura( $partes[0] ), $partes[1] ) ) {
			self::bloquear( 'Recarregue a página e envie o comentário de novo.' );
		}
		if ( time() - (int) $partes[0] < self::TEMPO_MINIMO ) {
			self::bloquear( 'Você enviou rápido demais. Volte, leia com calma e tente de novo.' );
		}
		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
		$chave = 'ga_cmt_' . md5( $ip );
		$n     = (int) get_transient( $chave );
		if ( $n >= self::POR_IP_10MIN ) {
			self::bloquear( 'Muitos comentários em pouco tempo. Tente de novo mais tarde.' );
		}
		set_transient( $chave, $n + 1, 10 * MINUTE_IN_SECONDS );
		return $dados;
	}
}
