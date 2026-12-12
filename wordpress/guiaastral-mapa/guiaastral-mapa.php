<?php
/**
 * Plugin Name:       GuiaAstral – Mapa Astral
 * Description:       Pede os dados de nascimento na página do produto (uma pessoa no mapa astral e na revolução solar, duas na sinastria), envia os pedidos pagos ao serviço de mapas do GuiaAstral, oferece o download do PDF em "Minha conta" e o mapa grátis com captura de contato ([guiaastral_mapa_gratis]), o horóscopo e as energias do dia ([guiaastral_horoscopo], [guiaastral_energias]), os depoimentos e logos de mídia cadastrados no painel o formulário da página Contato ([guiaastral_contato]) os comentários do blog com moderação e proteção contra spam os combos de produtos com desconto automático, o Receba todo dia (horóscopo por email) a lista da Brevo para quem compra e o app (PWA/Android) com notificações push.
 * Version:           0.16.0
 * Requires at least: 6.4
 * Requires PHP:      8.0
 * Requires Plugins:  woocommerce
 * Author:            GuiaAstral
 * License:           AGPL-3.0-or-later
 * Text Domain:       guiaastral-mapa
 *
 * WC requires at least: 8.0
 */

defined( 'ABSPATH' ) || exit;

define( 'GUIAASTRAL_VERSAO', '0.16.0' );
define( 'GUIAASTRAL_ARQUIVO', __FILE__ );
define( 'GUIAASTRAL_URL', plugin_dir_url( __FILE__ ) );

require_once __DIR__ . '/includes/class-guiaastral-config.php';
require_once __DIR__ . '/includes/class-guiaastral-cliente.php';
require_once __DIR__ . '/includes/class-guiaastral-formulario.php';
require_once __DIR__ . '/includes/class-guiaastral-pedidos.php';
require_once __DIR__ . '/includes/class-guiaastral-gratis.php';
require_once __DIR__ . '/includes/class-guiaastral-diario.php';
require_once __DIR__ . '/includes/class-guiaastral-conteudo.php';
require_once __DIR__ . '/includes/class-guiaastral-contato.php';
require_once __DIR__ . '/includes/class-guiaastral-comentarios.php';
require_once __DIR__ . '/includes/class-guiaastral-combos.php';
require_once __DIR__ . '/includes/class-guiaastral-clientes.php';
require_once __DIR__ . '/includes/class-guiaastral-receba.php';
require_once __DIR__ . '/includes/class-guiaastral-app.php';

// Compatível com a tabela nova de pedidos (HPOS) e com o checkout em blocos.
add_action(
	'before_woocommerce_init',
	function () {
		if ( class_exists( \Automattic\WooCommerce\Utilities\FeaturesUtil::class ) ) {
			\Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility( 'custom_order_tables', GUIAASTRAL_ARQUIVO, true );
			\Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility( 'cart_checkout_blocks', GUIAASTRAL_ARQUIVO, true );
		}
	}
);

add_action(
	'plugins_loaded',
	function () {
		if ( ! class_exists( 'WooCommerce' ) ) {
			add_action(
				'admin_notices',
				function () {
					echo '<div class="notice notice-error"><p>O plugin <strong>GuiaAstral – Mapa Astral</strong> precisa do WooCommerce ativo.</p></div>';
				}
			);
			return;
		}
		GuiaAstral_Config::iniciar();
		GuiaAstral_Formulario::iniciar();
		GuiaAstral_Pedidos::iniciar();
		GuiaAstral_Gratis::iniciar();
		GuiaAstral_Diario::iniciar();
		GuiaAstral_Conteudo::iniciar();
		GuiaAstral_Contato::iniciar();
		GuiaAstral_Comentarios::iniciar();
		GuiaAstral_Combos::iniciar();
		GuiaAstral_Clientes::iniciar();
		GuiaAstral_Receba::iniciar();
		GuiaAstral_App::iniciar();
	}
);
