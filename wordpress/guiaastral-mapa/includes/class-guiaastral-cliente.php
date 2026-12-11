<?php
/**
 * Conversa com o serviço de mapas. Toda chamada é assinada com HMAC-SHA256:
 *   X-GuiaAstral-Carimbo:    hora atual (segundos)
 *   X-GuiaAstral-Assinatura: hex( HMAC_SHA256( segredo, carimbo . "." . corpo ) )
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Cliente {

	/**
	 * @return array{ok: bool, codigo: int, corpo: string, mensagem: string}
	 */
	public static function chamar( $metodo, $caminho, $dados = null, $tempo_limite = 20 ) {
		$url     = GuiaAstral_Config::url_servico();
		$segredo = GuiaAstral_Config::segredo();
		if ( '' === $url || '' === $segredo ) {
			return array(
				'ok'       => false,
				'codigo'   => 0,
				'corpo'    => '',
				'mensagem' => 'Configure o endereço do serviço e o segredo em WooCommerce > GuiaAstral.',
			);
		}

		$corpo    = null === $dados ? '' : wp_json_encode( $dados );
		$carimbo  = (string) time();
		$resposta = wp_remote_request(
			$url . $caminho,
			array(
				'method'  => $metodo,
				'timeout' => $tempo_limite,
				'body'    => '' === $corpo ? null : $corpo,
				'headers' => array(
					'Content-Type'            => 'application/json',
					'X-GuiaAstral-Carimbo'    => $carimbo,
					'X-GuiaAstral-Assinatura' => hash_hmac( 'sha256', $carimbo . '.' . $corpo, $segredo ),
				),
			)
		);

		if ( is_wp_error( $resposta ) ) {
			return array(
				'ok'       => false,
				'codigo'   => 0,
				'corpo'    => '',
				'mensagem' => 'Sem resposta do serviço: ' . $resposta->get_error_message(),
			);
		}
		$codigo = (int) wp_remote_retrieve_response_code( $resposta );
		$texto  = (string) wp_remote_retrieve_body( $resposta );
		return array(
			'ok'       => $codigo >= 200 && $codigo < 300,
			'codigo'   => $codigo,
			'corpo'    => $texto,
			'mensagem' => sprintf( 'O serviço respondeu %d: %s', $codigo, mb_substr( wp_strip_all_tags( $texto ), 0, 300 ) ),
		);
	}

	/** Usado pelo botão "Testar conexão" na página de configurações. */
	public static function testar_conexao() {
		$saude = wp_remote_get( GuiaAstral_Config::url_servico() . '/saude', array( 'timeout' => 10 ) );
		if ( is_wp_error( $saude ) || 200 !== (int) wp_remote_retrieve_response_code( $saude ) ) {
			return array(
				'ok'       => false,
				'mensagem' => 'Não consegui acessar o serviço. Confira o endereço e se o servidor está ligado.',
			);
		}
		// Consulta um pedido que não existe: 404 = assinatura aceita; 401 = segredo diferente.
		$r = self::chamar( 'GET', '/pedidos/teste-de-conexao' );
		if ( 404 === $r['codigo'] ) {
			return array(
				'ok'       => true,
				'mensagem' => 'Tudo certo: o serviço está no ar e o segredo confere.',
			);
		}
		if ( 401 === $r['codigo'] ) {
			return array(
				'ok'       => false,
				'mensagem' => 'O serviço está no ar, mas recusou a assinatura. O segredo aqui precisa ser igual ao SEGREDO_WEBHOOK do servidor (e o relógio do site precisa estar certo).',
			);
		}
		return array(
			'ok'       => false,
			'mensagem' => $r['mensagem'],
		);
	}
}
