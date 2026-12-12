<?php
/**
 * Pedido pago -> serviço de mapas. Também cuida do reenvio, das novas tentativas
 * automáticas e do download do PDF em "Minha conta".
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Pedidos {

	const META_ESTADO     = '_guiaastral_estado';     // aceito | falhou
	const META_TENTATIVAS = '_guiaastral_tentativas';
	const ACAO_TENTAR     = 'guiaastral_tentar_de_novo';
	const GRUPO           = 'guiaastral';
	// Esperas entre tentativas, em minutos (depois da última, você recebe um email).
	const ESPERAS = array( 2, 10, 30, 120, 360 );

	public static function iniciar() {
		add_action( 'woocommerce_order_status_processing', array( __CLASS__, 'pedido_pago' ), 20, 2 );
		add_action( 'woocommerce_order_status_completed', array( __CLASS__, 'pedido_pago' ), 20, 2 );
		add_action( self::ACAO_TENTAR, array( __CLASS__, 'tentar_de_novo' ) );

		add_filter( 'woocommerce_order_actions', array( __CLASS__, 'acoes_do_pedido' ), 10, 2 );
		add_action( 'woocommerce_order_action_guiaastral_reenviar', array( __CLASS__, 'acao_reenviar' ) );
		add_action( 'woocommerce_order_action_guiaastral_estado', array( __CLASS__, 'acao_consultar_estado' ) );

		add_filter( 'woocommerce_hidden_order_itemmeta', array( __CLASS__, 'esconder_metas' ) );
		add_action( 'woocommerce_order_item_meta_end', array( __CLASS__, 'link_download' ), 10, 4 );
		add_action( 'rest_api_init', array( __CLASS__, 'rota_download' ) );
	}

	/** Identificador do mapa no serviço: um por item do pedido. */
	public static function id_no_servico( $pedido_id, $item_id ) {
		return $pedido_id . '-' . $item_id;
	}

	/** Itens do pedido que são mapas astrais. @return WC_Order_Item_Product[] */
	public static function itens_de_mapa( WC_Order $pedido ) {
		$itens = array();
		foreach ( $pedido->get_items() as $item ) {
			if ( $item->get_meta( GuiaAstral_Formulario::META_DADOS ) ) {
				$itens[] = $item;
			}
		}
		return $itens;
	}

	public static function corpo_do_pedido( WC_Order $pedido, WC_Order_Item_Product $item, $reenviar = false ) {
		$d     = $item->get_meta( GuiaAstral_Formulario::META_DADOS );
		if ( GuiaAstral_Formulario::e_tarot( $d ) ) {
			return array(
				'pedido_id'         => self::id_no_servico( $pedido->get_id(), $item->get_id() ),
				'nome'              => $d['nome'],
				'email'             => $pedido->get_billing_email(),
				'nome_destinatario' => trim( $pedido->get_billing_first_name() . ' ' . $pedido->get_billing_last_name() ) ?: null,
				'produto'           => 'tarot',
				'tema_tarot'        => $d['tema'],
				'pergunta_tarot'    => '' !== $d['pergunta'] ? $d['pergunta'] : null,
				'reenviar'          => (bool) $reenviar,
			);
		}
		$corpo = array(
			'pedido_id'         => self::id_no_servico( $pedido->get_id(), $item->get_id() ),
			'nome'              => $d['nome'],
			'email'             => $pedido->get_billing_email(),
			'nome_destinatario' => trim( $pedido->get_billing_first_name() . ' ' . $pedido->get_billing_last_name() ) ?: null,
			'data_nascimento'   => $d['data'],
			'hora_nascimento'   => $d['hora'] ? $d['hora'] : null,
			'cidade'            => array( 'geonames_id' => (int) $d['geonames_id'] ),
			'reenviar'          => (bool) $reenviar,
		);
		if ( GuiaAstral_Formulario::e_sinastria( $d ) ) {
			$p2                = $d['pessoa2'];
			$corpo['produto']  = 'sinastria';
			$corpo['pessoa2']  = array(
				'nome'            => $p2['nome'],
				'data_nascimento' => $p2['data'],
				'hora_nascimento' => $p2['hora'] ? $p2['hora'] : null,
				'cidade'          => array( 'geonames_id' => (int) $p2['geonames_id'] ),
			);
		} elseif ( GuiaAstral_Formulario::e_revolucao( $d ) ) {
			$corpo['produto']          = 'revolucao';
			$corpo['ano_revolucao']    = (int) $d['revolucao']['ano'];
			$corpo['cidade_revolucao'] = array( 'geonames_id' => (int) $d['revolucao']['geonames_id'] );
		} elseif ( GuiaAstral_Formulario::e_previsoes( $d ) ) {
			$corpo['produto']       = 'previsoes';
			$corpo['ano_previsoes'] = (int) $d['previsoes']['ano'];
		} elseif ( GuiaAstral_Formulario::e_dinheiro( $d ) ) {
			$corpo['produto'] = 'dinheiro';
		} elseif ( GuiaAstral_Formulario::e_sexualidade( $d ) ) {
			$corpo['produto']        = 'sexualidade';
			$corpo['maior_de_idade'] = true;
		}
		return $corpo;
	}

	/**
	 * Envia ao serviço os mapas do pedido que ainda não foram aceitos.
	 * Com $reenviar, manda todos de novo (gera e envia o email outra vez).
	 */
	public static function enviar( WC_Order $pedido, $reenviar = false ) {
		$itens = self::itens_de_mapa( $pedido );
		if ( ! $itens ) {
			return;
		}
		$tentar_de_novo = false;
		$todos_aceitos  = true;
		foreach ( $itens as $item ) {
			if ( ! $reenviar && 'aceito' === $item->get_meta( self::META_ESTADO ) ) {
				continue;
			}
			$r    = GuiaAstral_Cliente::chamar( 'POST', '/pedidos', self::corpo_do_pedido( $pedido, $item, $reenviar ) );
			$nome = GuiaAstral_Formulario::descricao( $item->get_meta( GuiaAstral_Formulario::META_DADOS ) );
			if ( $r['ok'] ) {
				$item->update_meta_data( self::META_ESTADO, 'aceito' );
				$item->save();
				$pedido->add_order_note( sprintf( '%s enviado para geração. O PDF chega por email em alguns minutos.', $nome ) );
				continue;
			}
			$todos_aceitos = false;
			$item->update_meta_data( self::META_ESTADO, 'falhou' );
			$item->save();
			$pedido->add_order_note( sprintf( 'Não consegui enviar ao serviço: %s. %s', $nome, $r['mensagem'] ) );
			if ( $r['codigo'] >= 400 && $r['codigo'] < 500 && 401 !== $r['codigo'] ) {
				// Dados recusados pelo serviço: tentar de novo não resolve.
				self::avisar_admin( $pedido, $r['mensagem'] );
			} else {
				// Serviço fora do ar, rede ou segredo errado: tenta de novo mais tarde.
				$tentar_de_novo = true;
			}
		}
		if ( $tentar_de_novo ) {
			self::agendar_nova_tentativa( $pedido );
		} elseif ( $todos_aceitos ) {
			$pedido->delete_meta_data( self::META_TENTATIVAS );
			$pedido->save();
			if ( GuiaAstral_Config::concluir_automaticamente() && $pedido->has_status( 'processing' ) ) {
				$pedido->update_status( 'completed', 'Mapa astral em geração.' );
			}
		}
	}

	public static function pedido_pago( $pedido_id, $pedido = null ) {
		$pedido = $pedido instanceof WC_Order ? $pedido : wc_get_order( $pedido_id );
		if ( $pedido ) {
			self::enviar( $pedido );
		}
	}

	private static function agendar_nova_tentativa( WC_Order $pedido ) {
		$tentativas = (int) $pedido->get_meta( self::META_TENTATIVAS );
		if ( $tentativas >= count( self::ESPERAS ) ) {
			self::avisar_admin( $pedido, 'O serviço não respondeu depois de várias tentativas.' );
			return;
		}
		$pedido->update_meta_data( self::META_TENTATIVAS, $tentativas + 1 );
		$pedido->save();
		$args = array( 'pedido_id' => $pedido->get_id() );
		if ( function_exists( 'as_schedule_single_action' ) && ! as_has_scheduled_action( self::ACAO_TENTAR, $args, self::GRUPO ) ) {
			as_schedule_single_action( time() + MINUTE_IN_SECONDS * self::ESPERAS[ $tentativas ], self::ACAO_TENTAR, $args, self::GRUPO );
		}
	}

	public static function tentar_de_novo( $pedido_id ) {
		$pedido = wc_get_order( $pedido_id );
		if ( $pedido && $pedido->is_paid() ) {
			self::enviar( $pedido );
		}
	}

	private static function avisar_admin( WC_Order $pedido, $motivo ) {
		$pedido->add_order_note( 'Atenção: o mapa astral não foi enviado. Confira os dados e use "Reenviar mapa astral".' );
		wp_mail(
			get_option( 'admin_email' ),
			sprintf( '[GuiaAstral] Mapa do pedido #%s não foi enviado', $pedido->get_order_number() ),
			sprintf(
				"O mapa astral do pedido #%s não foi enviado ao serviço.\n\nMotivo: %s\n\nAbra o pedido: %s\nDepois de corrigir, use a ação \"Reenviar mapa astral\".",
				$pedido->get_order_number(),
				$motivo,
				$pedido->get_edit_order_url()
			)
		);
	}

	// ---------- Ações no painel do pedido ----------

	public static function acoes_do_pedido( $acoes, $pedido = null ) {
		if ( $pedido instanceof WC_Order && ! self::itens_de_mapa( $pedido ) ) {
			return $acoes;
		}
		$acoes['guiaastral_reenviar'] = 'Reenviar mapa astral';
		$acoes['guiaastral_estado']   = 'Consultar estado do mapa astral';
		return $acoes;
	}

	public static function acao_reenviar( $pedido ) {
		$pedido->update_meta_data( self::META_TENTATIVAS, 0 );
		$pedido->save();
		self::enviar( $pedido, true );
	}

	public static function acao_consultar_estado( $pedido ) {
		$nomes = array(
			'pendente'    => 'na fila',
			'processando' => 'sendo gerado',
			'enviado'     => 'enviado por email',
			'erro'        => 'com erro',
		);
		foreach ( self::itens_de_mapa( $pedido ) as $item ) {
			$nome = GuiaAstral_Formulario::descricao( $item->get_meta( GuiaAstral_Formulario::META_DADOS ) );
			$r    = GuiaAstral_Cliente::chamar( 'GET', '/pedidos/' . self::id_no_servico( $pedido->get_id(), $item->get_id() ) );
			if ( $r['ok'] ) {
				$j      = json_decode( $r['corpo'], true );
				$estado = $nomes[ $j['estado'] ] ?? $j['estado'];
				$nota   = sprintf( '%s: %s.', $nome, $estado );
				if ( ! empty( $j['erro'] ) ) {
					$nota .= ' Erro: ' . $j['erro'];
				}
			} elseif ( 404 === $r['codigo'] ) {
				$nota = sprintf( '%s: o serviço não recebeu este pedido. Use "Reenviar mapa astral".', $nome );
			} else {
				$nota = sprintf( '%s: não consegui consultar. %s', $nome, $r['mensagem'] );
			}
			$pedido->add_order_note( $nota );
		}
	}

	public static function esconder_metas( $metas ) {
		return array_merge( $metas, array( GuiaAstral_Formulario::META_DADOS, self::META_ESTADO ) );
	}

	// ---------- Download em "Minha conta" ----------

	public static function link_download( $item_id, $item, $pedido, $texto_puro = false ) {
		if ( $texto_puro || ! is_user_logged_in() || ! is_account_page() ) {
			return;
		}
		if ( 'aceito' !== $item->get_meta( self::META_ESTADO ) ) {
			return;
		}
		$url = add_query_arg(
			'_wpnonce',
			wp_create_nonce( 'wp_rest' ),
			rest_url( sprintf( 'guiaastral/v1/pdf/%d/%d', $pedido->get_id(), $item_id ) )
		);
		$d = (array) $item->get_meta( GuiaAstral_Formulario::META_DADOS );
		if ( GuiaAstral_Formulario::e_sinastria( $d ) ) {
			$rotulo = 'Baixar a sinastria (PDF)';
		} elseif ( GuiaAstral_Formulario::e_revolucao( $d ) ) {
			$rotulo = 'Baixar a Revolução Solar (PDF)';
		} elseif ( GuiaAstral_Formulario::e_previsoes( $d ) ) {
			$rotulo = 'Baixar as Previsões do Ano (PDF)';
		} elseif ( GuiaAstral_Formulario::e_dinheiro( $d ) ) {
			$rotulo = 'Baixar o Mapa do Dinheiro (PDF)';
		} elseif ( GuiaAstral_Formulario::e_sexualidade( $d ) ) {
			$rotulo = 'Baixar o Mapa da Sexualidade (PDF)';
		} elseif ( GuiaAstral_Formulario::e_tarot( $d ) ) {
			$rotulo = 'Baixar a Tiragem de Tarot (PDF)';
		} else {
			$rotulo = 'Baixar o mapa astral (PDF)';
		}
		printf( '<p class="guiaastral-download"><a class="button" href="%s">%s</a></p>', esc_url( $url ), esc_html( $rotulo ) );
	}

	public static function rota_download() {
		register_rest_route(
			'guiaastral/v1',
			'/pdf/(?P<pedido>\d+)/(?P<item>\d+)',
			array(
				'methods'             => 'GET',
				'callback'            => array( __CLASS__, 'baixar_pdf' ),
				'permission_callback' => function ( WP_REST_Request $req ) {
					$pedido = wc_get_order( (int) $req['pedido'] );
					if ( ! $pedido ) {
						return false;
					}
					return current_user_can( 'manage_woocommerce' )
						|| ( get_current_user_id() && (int) $pedido->get_customer_id() === get_current_user_id() );
				},
			)
		);
	}

	public static function baixar_pdf( WP_REST_Request $req ) {
		$pedido = wc_get_order( (int) $req['pedido'] );
		$item   = $pedido ? $pedido->get_item( (int) $req['item'] ) : null;
		if ( ! $item || ! $item->get_meta( GuiaAstral_Formulario::META_DADOS ) ) {
			return new WP_Error( 'guiaastral_nao_encontrado', 'Mapa não encontrado.', array( 'status' => 404 ) );
		}
		$r = GuiaAstral_Cliente::chamar( 'GET', '/pedidos/' . self::id_no_servico( $pedido->get_id(), $item->get_id() ) . '/pdf', null, 60 );
		if ( ! $r['ok'] || 0 !== strpos( $r['corpo'], '%PDF' ) ) {
			return new WP_Error(
				'guiaastral_indisponivel',
				'O PDF ainda não está pronto. Tente de novo em alguns minutos ou fale com a gente.',
				array( 'status' => 404 )
			);
		}
		$d    = $item->get_meta( GuiaAstral_Formulario::META_DADOS );
		if ( GuiaAstral_Formulario::e_sinastria( $d ) ) {
			$nome = 'Sinastria - ' . $d['nome'] . ' e ' . $d['pessoa2']['nome'] . '.pdf';
		} elseif ( GuiaAstral_Formulario::e_revolucao( $d ) ) {
			$nome = 'Revolucao Solar ' . $d['revolucao']['ano'] . ' - ' . $d['nome'] . '.pdf';
		} elseif ( GuiaAstral_Formulario::e_previsoes( $d ) ) {
			$nome = 'Previsoes ' . $d['previsoes']['ano'] . ' - ' . $d['nome'] . '.pdf';
		} elseif ( GuiaAstral_Formulario::e_dinheiro( $d ) ) {
			$nome = 'Mapa do Dinheiro - ' . $d['nome'] . '.pdf';
		} elseif ( GuiaAstral_Formulario::e_sexualidade( $d ) ) {
			$nome = 'Mapa da Sexualidade - ' . $d['nome'] . '.pdf';
		} elseif ( GuiaAstral_Formulario::e_tarot( $d ) ) {
			$nome = 'Tiragem de Tarot - ' . $d['nome'] . '.pdf';
		} else {
			$nome = 'Mapa Astral - ' . $d['nome'] . '.pdf';
		}
		$nome = sanitize_file_name( $nome );
		nocache_headers();
		header( 'Content-Type: application/pdf' );
		header( 'Content-Disposition: attachment; filename="' . $nome . '"' );
		header( 'Content-Length: ' . strlen( $r['corpo'] ) );
		echo $r['corpo']; // phpcs:ignore WordPress.Security.EscapeOutput -- conteúdo binário do PDF.
		exit;
	}
}
