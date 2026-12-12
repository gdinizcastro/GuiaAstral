<?php
/**
 * Todo cliente que compra entra na lista "Segunda Compra" da Brevo (via serviço de mapas).
 *
 * - Dispara quando o pedido fica pago (em andamento ou concluído), uma vez por pedido.
 * - Não duplica: a Brevo atualiza o contato se o email já existe.
 * - Se o serviço ou a Brevo falharem, tenta de novo depois (até 5 vezes) e nunca atrapalha o pedido.
 * - Avisa no checkout (texto da política de privacidade) que o email recebe novidades.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Clientes {

	const META_FEITO  = '_guiaastral_lista_clientes'; // yes quando já está na lista
	const ACAO_TENTAR = 'guiaastral_lista_clientes_tentar';
	const ESPERAS     = array( 300, 1800, 7200, 21600, 86400 ); // segundos entre tentativas

	public static function iniciar() {
		add_action( 'woocommerce_order_status_processing', array( __CLASS__, 'pedido_pago' ), 30 );
		add_action( 'woocommerce_order_status_completed', array( __CLASS__, 'pedido_pago' ), 30 );
		add_action( self::ACAO_TENTAR, array( __CLASS__, 'tentar_de_novo' ), 10, 2 );
		add_filter( 'woocommerce_get_privacy_policy_text', array( __CLASS__, 'aviso_checkout' ), 20, 2 );
	}

	public static function pedido_pago( $pedido_id ) {
		self::enviar( (int) $pedido_id, 0 );
	}

	public static function tentar_de_novo( $pedido_id, $tentativa = 1 ) {
		self::enviar( (int) $pedido_id, (int) $tentativa );
	}

	private static function enviar( $pedido_id, $tentativa ) {
		try {
			$pedido = wc_get_order( $pedido_id );
			if ( ! $pedido || 'yes' === $pedido->get_meta( self::META_FEITO ) ) {
				return;
			}
			$email = $pedido->get_billing_email();
			if ( ! is_email( $email ) ) {
				return;
			}
			$nome = trim( $pedido->get_billing_first_name() . ' ' . $pedido->get_billing_last_name() );
			$r    = GuiaAstral_Cliente::chamar( 'POST', '/clientes', array( 'email' => $email, 'nome' => $nome ), 25 );
			if ( $r['ok'] ) {
				$pedido->update_meta_data( self::META_FEITO, 'yes' );
				$pedido->add_order_note( 'Email do cliente adicionado à lista da Brevo (Segunda Compra).' );
				$pedido->save();
				return;
			}
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->warning( 'Lista de clientes (pedido ' . $pedido_id . '): ' . $r['mensagem'], array( 'source' => 'guiaastral' ) );
			}
			if ( isset( self::ESPERAS[ $tentativa ] ) ) {
				wp_schedule_single_event( time() + self::ESPERAS[ $tentativa ], self::ACAO_TENTAR, array( $pedido_id, $tentativa + 1 ) );
			} else {
				$pedido->add_order_note( 'Não consegui adicionar o email à lista da Brevo (Segunda Compra) depois de várias tentativas. Veja WooCommerce > Status > Logs (guiaastral).' );
			}
		} catch ( \Throwable $e ) {
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->error( 'Lista de clientes: ' . $e->getMessage(), array( 'source' => 'guiaastral' ) );
			}
		}
	}

	/** Frase extra no texto de privacidade do checkout (vale para o checkout em blocos e para o clássico). */
	public static function aviso_checkout( $texto, $tipo ) {
		if ( 'checkout' !== $tipo ) {
			return $texto;
		}
		return $texto . ' Também usaremos o seu e-mail para enviar novidades e ofertas do GuiaAstral. Você pode cancelar quando quiser, pelo link no fim de cada e-mail.';
	}
}
