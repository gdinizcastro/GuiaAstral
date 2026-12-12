<?php
/**
 * App GuiaAstral (PWA + app Android da Play Store) e notificações push.
 *
 * - Manifest (/?guiaastral_manifest=1), service worker (/?guiaastral_sw=1), página offline e o
 *   /.well-known/assetlinks.json que liga o app da Play Store ao site.
 * - Página /app/ ([guiaastral_app]) pensada para o celular: horóscopo do signo escolhido e
 *   energias do dia, mapa grátis, produtos e blog, nessa ordem.
 * - "Modo app": quando o site é aberto pelo app Android, o navegador marca a sessão
 *   (?origem=app ou referrer android-app://) e o site esconde o que não deve aparecer no app
 *   (Mapa da Sexualidade e, conforme a opção, preços e compra). Tudo no navegador, para
 *   funcionar com o cache do LiteSpeed.
 * - Notificações: o navegador assina com a chave pública VAPID do serviço; o WordPress repassa
 *   (assinado) ao serviço, que guarda o signo e manda o horóscopo às 7h. O painel
 *   WooCommerce > App e notificações manda avisos manuais.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_App {

	const OPCAO         = 'guiaastral_app';
	const OPCAO_PAGINA  = 'guiaastral_pagina_app';
	const OPCAO_CHAVE   = 'guiaastral_vapid_publica';
	const POR_IP_HORA   = 30;
	const COR_FUNDO     = '#0E1426';
	const NOME          = 'GuiaAstral: Horóscopo e Mapa Astral';
	const NOME_CURTO    = 'GuiaAstral';
	const PACOTE_PADRAO = 'shop.guiaastral.app';

	public static function iniciar() {
		add_action( 'init', array( __CLASS__, 'servir_arquivos' ), 1 );
		add_action( 'wp_head', array( __CLASS__, 'cabecalho' ), 1 );
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'scripts' ) );
		add_action( 'wp_footer', array( __CLASS__, 'barra_app' ) );
		add_shortcode( 'guiaastral_app', array( __CLASS__, 'shortcode' ) );
		add_shortcode( 'guiaastral_notificacoes', array( __CLASS__, 'cartao_notificacoes' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'rotas' ) );
		add_action( 'admin_init', array( __CLASS__, 'criar_pagina' ) );
		add_action( 'admin_init', array( __CLASS__, 'registrar' ) );
		add_action( 'admin_menu', array( __CLASS__, 'menu' ), 62 );
		add_action( 'admin_post_guiaastral_push_enviar', array( __CLASS__, 'enviar_aviso' ) );
		add_action( 'admin_enqueue_scripts', array( __CLASS__, 'scripts_admin' ) );
	}

	// ---------------------------------------------------------------- opções

	public static function opcoes() {
		$o = get_option( self::OPCAO, array() );
		return wp_parse_args(
			is_array( $o ) ? $o : array(),
			array(
				'loja'                 => 'vitrine', // vitrine | completa | esconder
				'esconder_sexualidade' => 1,
				'pacote'               => self::PACOTE_PADRAO,
				'digitais'             => '',
				'link_play'            => '',
			)
		);
	}

	public static function url_app() {
		$id = (int) get_option( self::OPCAO_PAGINA );
		if ( $id && 'publish' === get_post_status( $id ) ) {
			return get_permalink( $id );
		}
		return home_url( '/app/' );
	}

	/** Chave pública VAPID (pedida ao serviço uma vez e guardada). */
	public static function chave_publica() {
		$chave = (string) get_option( self::OPCAO_CHAVE, '' );
		if ( '' !== $chave || get_transient( 'guiaastral_vapid_espera' ) || '' === GuiaAstral_Config::url_servico() ) {
			return $chave;
		}
		$r = wp_remote_get( GuiaAstral_Config::url_servico() . '/push/chave', array( 'timeout' => 6 ) );
		if ( ! is_wp_error( $r ) && 200 === (int) wp_remote_retrieve_response_code( $r ) ) {
			$dados = json_decode( (string) wp_remote_retrieve_body( $r ), true );
			if ( is_array( $dados ) && ! empty( $dados['chave'] ) && preg_match( '/^[A-Za-z0-9_-]{80,100}$/', $dados['chave'] ) ) {
				update_option( self::OPCAO_CHAVE, $dados['chave'], true );
				return $dados['chave'];
			}
		}
		set_transient( 'guiaastral_vapid_espera', 1, 10 * MINUTE_IN_SECONDS );
		return '';
	}

	// ---------------------------------------------------------------- arquivos do app

	private static function nao_guardar_em_cache() {
		do_action( 'litespeed_control_set_nocache', 'guiaastral: arquivo do app' );
		nocache_headers();
	}

	public static function servir_arquivos() {
		// phpcs:disable WordPress.Security.NonceVerification
		if ( isset( $_GET['guiaastral_manifest'] ) ) {
			self::manifest();
		} elseif ( isset( $_GET['guiaastral_sw'] ) ) {
			self::service_worker();
		} elseif ( isset( $_GET['guiaastral_offline'] ) ) {
			self::offline();
		}
		// phpcs:enable
		$caminho = (string) wp_parse_url( isset( $_SERVER['REQUEST_URI'] ) ? wp_unslash( $_SERVER['REQUEST_URI'] ) : '', PHP_URL_PATH ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
		$base    = rtrim( (string) wp_parse_url( home_url( '/' ), PHP_URL_PATH ), '/' );
		if ( $base . '/.well-known/assetlinks.json' === $caminho ) {
			self::assetlinks();
		}
	}

	private static function icone( $arquivo ) {
		return GUIAASTRAL_URL . 'assets/app/' . $arquivo;
	}

	public static function dados_manifest() {
		$app = wp_make_link_relative( self::url_app() );
		return array(
			'id'               => '/app/',
			'name'             => self::NOME,
			'short_name'       => self::NOME_CURTO,
			'description'      => 'Horóscopo do dia, energias do dia, mapa astral grátis e leituras astrológicas em PDF.',
			'lang'             => 'pt-BR',
			'dir'              => 'ltr',
			'start_url'        => $app,
			'scope'            => '/',
			'display'          => 'standalone',
			'orientation'      => 'portrait',
			'background_color' => self::COR_FUNDO,
			'theme_color'      => self::COR_FUNDO,
			'categories'       => array( 'lifestyle', 'entertainment' ),
			'icons'            => array(
				array( 'src' => self::icone( 'icone-192.png' ), 'sizes' => '192x192', 'type' => 'image/png', 'purpose' => 'any' ),
				array( 'src' => self::icone( 'icone-512.png' ), 'sizes' => '512x512', 'type' => 'image/png', 'purpose' => 'any' ),
				array( 'src' => self::icone( 'icone-maskable-512.png' ), 'sizes' => '512x512', 'type' => 'image/png', 'purpose' => 'maskable' ),
			),
			'shortcuts'        => array(
				array( 'name' => 'Horóscopo de hoje', 'url' => $app . '#hoje', 'icons' => array( array( 'src' => self::icone( 'icone-96.png' ), 'sizes' => '96x96' ) ) ),
				array( 'name' => 'Mapa astral grátis', 'url' => $app . '#mapa-gratis', 'icons' => array( array( 'src' => self::icone( 'icone-96.png' ), 'sizes' => '96x96' ) ) ),
			),
		);
	}

	private static function manifest() {
		do_action( 'litespeed_control_set_ttl', DAY_IN_SECONDS );
		header( 'Content-Type: application/manifest+json; charset=utf-8' );
		header( 'Cache-Control: public, max-age=3600' );
		echo wp_json_encode( self::dados_manifest(), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT );
		exit;
	}

	private static function service_worker() {
		self::nao_guardar_em_cache();
		header( 'Content-Type: application/javascript; charset=utf-8' );
		header( 'Service-Worker-Allowed: /' );
		$js = (string) file_get_contents( dirname( GUIAASTRAL_ARQUIVO ) . '/assets/sw.js' ); // phpcs:ignore WordPress.WP.AlternativeFunctions
		echo strtr( // phpcs:ignore WordPress.Security.EscapeOutput
			$js,
			array(
				'__VERSAO__'  => GUIAASTRAL_VERSAO,
				'__OFFLINE__' => esc_url_raw( home_url( '/?guiaastral_offline=1' ) ),
				'__ICONE__'   => esc_url_raw( self::icone( 'icone-192.png' ) ),
				'__BADGE__'   => esc_url_raw( self::icone( 'badge-96.png' ) ),
				'__APP__'     => esc_url_raw( self::url_app() ),
				'__REST__'    => esc_url_raw( rest_url( 'guiaastral/v1/push/inscrever' ) ),
				'__CHAVE__'   => preg_replace( '/[^A-Za-z0-9_-]/', '', self::chave_publica() ),
			)
		);
		exit;
	}

	private static function offline() {
		self::nao_guardar_em_cache();
		header( 'Content-Type: text/html; charset=utf-8' );
		$icone = esc_url( self::icone( 'icone-192.png' ) );
		echo '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
			. '<meta name="robots" content="noindex"><title>Sem conexão · GuiaAstral</title><style>'
			. 'body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#0E1426;color:#F6E9D5;font-family:system-ui,sans-serif;text-align:center;padding:24px;box-sizing:border-box}'
			. 'img{width:96px;height:96px;border-radius:24px}h1{font-family:Georgia,serif;font-weight:500;color:#DFB365;margin:18px 0 8px}'
			. 'button{margin-top:18px;background:#DFB365;color:#0E1426;border:0;border-radius:999px;padding:12px 26px;font-size:16px;font-weight:700}</style></head>'
			. '<body><div><img src="' . $icone . '" alt=""><h1>Sem conexão</h1><p>Parece que a internet caiu. Assim que voltar, o céu de hoje estará aqui.</p>'
			. '<button onclick="location.reload()">Tentar de novo</button></div></body></html>'; // phpcs:ignore WordPress.Security.EscapeOutput
		exit;
	}

	/** Digitais SHA-256 válidas (formato AA:BB:...) escritas no painel. */
	public static function digitais() {
		$saida = array();
		foreach ( preg_split( '/[\s,;]+/', strtoupper( (string) self::opcoes()['digitais'] ) ) as $d ) {
			if ( preg_match( '/^([0-9A-F]{2}:){31}[0-9A-F]{2}$/', $d ) ) {
				$saida[] = $d;
			}
		}
		return array_values( array_unique( $saida ) );
	}

	public static function json_assetlinks() {
		$o = self::opcoes();
		return wp_json_encode(
			array(
				array(
					'relation' => array( 'delegate_permission/common.handle_all_urls' ),
					'target'   => array(
						'namespace'                => 'android_app',
						'package_name'             => $o['pacote'],
						'sha256_cert_fingerprints' => self::digitais(),
					),
				),
			),
			JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT
		);
	}

	private static function assetlinks() {
		self::nao_guardar_em_cache();
		header( 'Content-Type: application/json' );
		header( 'Access-Control-Allow-Origin: *' );
		echo self::json_assetlinks(); // phpcs:ignore WordPress.Security.EscapeOutput
		exit;
	}

	// ---------------------------------------------------------------- páginas do site

	public static function cabecalho() {
		$o = self::opcoes();
		?>
<link rel="manifest" href="<?php echo esc_url( home_url( '/?guiaastral_manifest=1' ) ); ?>">
<meta name="theme-color" content="<?php echo esc_attr( self::COR_FUNDO ); ?>">
<link rel="apple-touch-icon" href="<?php echo esc_url( self::icone( 'apple-touch-icon.png' ) ); ?>">
<script>(function(){try{var d=document.documentElement,s=sessionStorage,r=document.referrer||'';if(/[?&]origem=app(&|$)/.test(location.search)||r.indexOf('android-app://')===0){s.setItem('ga_app','1');}if(s.getItem('ga_app')==='1'){d.className+=' ga-app ga-app-loja-<?php echo esc_js( $o['loja'] ); ?><?php echo $o['esconder_sexualidade'] ? ' ga-app-sem-18' : ''; ?>';}}catch(e){}})();</script>
		<?php
	}

	public static function scripts() {
		$o = self::opcoes();
		wp_enqueue_style( 'guiaastral-app', GUIAASTRAL_URL . 'assets/app.css', array(), GUIAASTRAL_VERSAO );
		wp_enqueue_script( 'guiaastral-app', GUIAASTRAL_URL . 'assets/app.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script( 'guiaastral-app', 'GuiaAstralApp', self::dados_js( $o ) );
	}

	private static function dados_js( $o ) {
		return array(
			'sw'          => home_url( '/?guiaastral_sw=1' ),
			'chave'       => self::chave_publica(),
			'inscrever'   => rest_url( 'guiaastral/v1/push/inscrever' ),
			'cancelar'    => rest_url( 'guiaastral/v1/push/cancelar' ),
			'app'         => self::url_app(),
			'loja'        => $o['loja'],
			'sem18'       => (bool) $o['esconder_sexualidade'],
			'linkPlay'    => $o['link_play'],
			'horaPush'    => 7,
			'carrinho'    => function_exists( 'wc_get_cart_url' ) ? wp_make_link_relative( wc_get_cart_url() ) : '/carrinho/',
			'checkout'    => function_exists( 'wc_get_checkout_url' ) ? wp_make_link_relative( wc_get_checkout_url() ) : '/finalizar-compra/',
			'signos'      => array_map(
				function ( $s ) {
					return $s[0];
				},
				GuiaAstral_Diario::SIGNOS
			),
		);
	}

	/** Barra de navegação de baixo, mostrada só dentro do app (o CSS decide). */
	public static function barra_app() {
		$app   = self::url_app();
		$itens = array(
			array( $app . '#hoje', 'Hoje', '☾' ),
			array( home_url( '/horoscopo/' ), 'Signos', '♈&#xFE0E;' ),
			array( $app . '#mapa-gratis', 'Mapa grátis', '✦' ),
		);
		if ( 'esconder' !== self::opcoes()['loja'] ) {
			$itens[] = array( $app . '#produtos', 'Leituras', '◈' );
		}
		$itens[] = array( home_url( '/blog/' ), 'Blog', '✎' );
		echo '<nav class="ga-app-barra" aria-label="Navegação do app">';
		foreach ( $itens as $i ) {
			printf(
				'<a href="%s"><span class="ga-app-barra-icone" aria-hidden="true">%s</span><span>%s</span></a>',
				esc_url( $i[0] ),
				$i[2], // phpcs:ignore WordPress.Security.EscapeOutput -- entidades fixas
				esc_html( $i[1] )
			);
		}
		echo '</nav>';
		echo '<div class="ga-app-aviso-loja" hidden><div><p class="ga-app-aviso-titulo">Disponível no site</p><p>As leituras completas em PDF são vendidas no site <strong>guiaastral.shop</strong>. Aqui no app você tem o horóscopo, as energias do dia e o mapa grátis.</p><button type="button" class="ga-app-aviso-fechar">Entendi</button></div></div>';
	}

	/** Cria a página /app/ uma vez. */
	public static function criar_pagina() {
		if ( get_option( self::OPCAO_PAGINA ) || ! current_user_can( 'publish_pages' ) ) {
			return;
		}
		$existente = get_page_by_path( 'app' );
		if ( $existente ) {
			update_option( self::OPCAO_PAGINA, $existente->ID );
			return;
		}
		$id = wp_insert_post(
			array(
				'post_type'    => 'page',
				'post_status'  => 'publish',
				'post_title'   => 'Hoje no céu',
				'post_name'    => 'app',
				'post_content' => "<!-- wp:shortcode -->\n[guiaastral_app]\n<!-- /wp:shortcode -->",
				'page_template' => 'pagina-larga',
			)
		);
		update_option( self::OPCAO_PAGINA, $id ? (int) $id : 1 );
	}

	// ---------------------------------------------------------------- tela inicial do app

	private static function primeira_frase( $texto ) {
		if ( preg_match( '/^.+?[.!?](?=\s|$)/u', (string) $texto, $m ) ) {
			return $m[0];
		}
		return (string) $texto;
	}

	public static function shortcode() {
		do_action( 'litespeed_control_set_ttl', 3 * HOUR_IN_SECONDS );
		$d   = GuiaAstral_Diario::dados();
		$o   = self::opcoes();
		ob_start();
		?>
		<div class="ga-app-inicio">
			<section class="ga-app-secao ga-app-hoje" id="hoje">
				<?php if ( $d ) : ?>
					<p class="ga-app-data"><?php echo esc_html( ucfirst( $d['dia_semana'] ) . ', ' . $d['data_extenso'] ); ?> · Lua em <?php echo esc_html( $d['lua']['signo'] ); ?></p>
				<?php endif; ?>
				<h2 class="ga-app-titulo">Seu horóscopo de hoje</h2>

				<div class="ga-app-escolha" data-ga-escolha>
					<p class="ga-app-sub">Escolha o seu signo. O app guarda a escolha neste aparelho.</p>
					<div class="ga-app-grade-signos">
						<?php foreach ( GuiaAstral_Diario::SIGNOS as $chave => $info ) : ?>
							<button type="button" class="ga-app-botao-signo" data-signo="<?php echo esc_attr( $chave ); ?>">
								<span class="ga-app-glifo" aria-hidden="true"><?php echo esc_html( $info[1] ); ?>&#xFE0E;</span>
								<span class="ga-app-nome"><?php echo esc_html( $info[0] ); ?></span>
								<span class="ga-app-datas"><?php echo esc_html( $info[2] ); ?></span>
							</button>
						<?php endforeach; ?>
					</div>
				</div>

				<?php if ( $d ) : ?>
					<?php foreach ( $d['signos'] as $s ) : ?>
						<article class="ga-app-signo" data-signo="<?php echo esc_attr( $s['chave'] ); ?>" hidden>
							<header class="ga-app-signo-topo">
								<span class="ga-app-glifo" aria-hidden="true"><?php echo esc_html( GuiaAstral_Diario::SIGNOS[ $s['chave'] ][1] ?? '' ); ?>&#xFE0E;</span>
								<div>
									<h3><?php echo esc_html( $s['nome'] ); ?></h3>
									<p><?php echo esc_html( $s['datas'] ); ?></p>
								</div>
								<button type="button" class="ga-app-trocar" data-ga-trocar>Trocar signo</button>
							</header>
							<?php
							$partes = array(
								'Panorama do dia'    => $s['geral'] ?? '',
								'Amor e relações'    => $s['amor'] ?? '',
								'Trabalho e energia' => $s['trabalho'] ?? '',
								'Conselho do dia'    => $s['conselho'] ?? '',
							);
							foreach ( $partes as $rotulo => $texto ) :
								if ( '' === trim( (string) $texto ) ) {
									continue;
								}
								?>
								<p class="ga-app-rotulo"><?php echo esc_html( $rotulo ); ?></p>
								<p class="ga-app-texto"><?php echo esc_html( $texto ); ?></p>
							<?php endforeach; ?>
							<p class="ga-app-sorte">
								<?php if ( isset( $s['numero_sorte'] ) ) : ?>
									<span><strong>Número da sorte</strong> <?php echo esc_html( $s['numero_sorte'] ); ?></span>
								<?php endif; ?>
								<?php if ( ! empty( $s['cor'] ) ) : ?>
									<span><strong>Cor</strong> <?php echo esc_html( is_array( $s['cor'] ) ? ( $s['cor']['nome'] ?? '' ) : $s['cor'] ); ?></span>
								<?php endif; ?>
							</p>
							<a class="ga-app-link" href="<?php echo esc_url( home_url( '/horoscopo/' . $s['chave'] . '/' ) ); ?>">Ver a página completa de <?php echo esc_html( $s['nome'] ); ?> ›</a>
						</article>
					<?php endforeach; ?>
				<?php else : ?>
					<p class="ga-app-sub">O céu de hoje está sendo calculado. Volte em alguns minutos. ✨</p>
				<?php endif; ?>
			</section>

			<section class="ga-app-secao" id="notificacoes">
				<?php echo self::cartao_notificacoes(); // phpcs:ignore WordPress.Security.EscapeOutput ?>
			</section>

			<section class="ga-app-secao ga-app-energias" id="energias">
				<h2 class="ga-app-titulo">As energias do dia</h2>
				<?php echo do_shortcode( '[guiaastral_energias estreito="1"]' ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
			</section>

			<section class="ga-app-secao ga-app-gratis" id="mapa-gratis">
				<h2 class="ga-app-titulo">Seu mapa astral grátis</h2>
				<p class="ga-app-sub">Descubra o seu Sol, a sua Lua e o seu Ascendente em um minuto.</p>
				<?php echo do_shortcode( '[guiaastral_mapa_gratis]' ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
			</section>

			<?php if ( 'esconder' !== $o['loja'] ) : ?>
				<section class="ga-app-secao ga-app-produtos" id="produtos">
					<h2 class="ga-app-titulo">Leituras completas</h2>
					<p class="ga-app-sub">Relatórios em PDF, feitos com os seus dados de nascimento.</p>
					<?php echo self::lista_produtos( $o ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
				</section>
			<?php endif; ?>

			<section class="ga-app-secao ga-app-blog" id="blog">
				<h2 class="ga-app-titulo">Do blog</h2>
				<?php echo self::lista_posts(); // phpcs:ignore WordPress.Security.EscapeOutput ?>
				<a class="ga-app-link" href="<?php echo esc_url( home_url( '/blog/' ) ); ?>">Ver todos os artigos ›</a>
			</section>
		</div>
		<?php
		return ob_get_clean();
	}

	private static function lista_produtos( $o ) {
		if ( ! function_exists( 'wc_get_products' ) ) {
			return '';
		}
		$excluir = $o['esconder_sexualidade'] ? array_map( 'intval', (array) GuiaAstral_Config::produtos_sexualidade() ) : array();
		$produtos = wc_get_products(
			array(
				'status'  => 'publish',
				'limit'   => 12,
				'orderby' => 'menu_order',
				'order'   => 'ASC',
				'exclude' => $excluir,
			)
		);
		ob_start();
		echo '<div class="ga-app-produtos-lista">';
		foreach ( $produtos as $p ) {
			if ( false !== strpos( $p->get_slug(), 'sexualidade' ) && $o['esconder_sexualidade'] ) {
				continue;
			}
			$img = wp_get_attachment_image_url( $p->get_image_id(), 'medium' );
			?>
			<a class="ga-app-produto" href="<?php echo esc_url( get_permalink( $p->get_id() ) ); ?>">
				<?php if ( $img ) : ?>
					<img src="<?php echo esc_url( $img ); ?>" alt="" loading="lazy">
				<?php endif; ?>
				<span class="ga-app-produto-texto">
					<strong><?php echo esc_html( $p->get_name() ); ?></strong>
					<span><?php echo esc_html( wp_trim_words( wp_strip_all_tags( $p->get_short_description() ?: $p->get_description() ), 16 ) ); ?></span>
					<?php if ( 'completa' === $o['loja'] ) : ?>
						<span class="ga-app-produto-preco"><?php echo wp_kses_post( $p->get_price_html() ); ?></span>
					<?php endif; ?>
				</span>
			</a>
			<?php
		}
		echo '</div>';
		if ( 'vitrine' === $o['loja'] ) {
			echo '<p class="ga-app-nota">Disponíveis no site guiaastral.shop.</p>';
		}
		return ob_get_clean();
	}

	private static function lista_posts() {
		$posts = get_posts( array( 'numberposts' => 4, 'post_status' => 'publish' ) );
		ob_start();
		echo '<div class="ga-app-posts">';
		foreach ( $posts as $p ) {
			$img = get_the_post_thumbnail_url( $p, 'medium' );
			?>
			<a class="ga-app-post" href="<?php echo esc_url( get_permalink( $p ) ); ?>">
				<?php if ( $img ) : ?>
					<img src="<?php echo esc_url( $img ); ?>" alt="" loading="lazy">
				<?php endif; ?>
				<strong><?php echo esc_html( get_the_title( $p ) ); ?></strong>
			</a>
			<?php
		}
		echo '</div>';
		return ob_get_clean();
	}

	/** Cartão "Receber notificações" ([guiaastral_notificacoes]). O JS cuida de tudo. */
	public static function cartao_notificacoes() {
		ob_start();
		?>
		<div class="ga-app-notif" data-ga-notif hidden>
			<p class="ga-app-notif-icone" aria-hidden="true">🔔</p>
			<div class="ga-app-notif-corpo">
				<p class="ga-app-notif-titulo" data-ga-notif-titulo>Seu horóscopo todo dia às 7h</p>
				<p class="ga-app-notif-texto" data-ga-notif-texto>Ative as notificações e receba o horóscopo do seu signo toda manhã, além de avisos de Lua cheia e datas especiais.</p>
				<p class="ga-app-notif-erro" data-ga-notif-erro role="alert" hidden></p>
				<button type="button" class="ga-app-notif-botao" data-ga-notif-ativar>Ativar notificações</button>
				<button type="button" class="ga-app-notif-desligar" data-ga-notif-desligar hidden>Desligar notificações</button>
				<p class="ga-app-notif-email">Prefere por e-mail? <a href="<?php echo esc_url( home_url( '/receba-todo-dia/' ) ); ?>">Receba todo dia no seu e-mail</a>.</p>
			</div>
		</div>
		<?php
		return ob_get_clean();
	}

	// ---------------------------------------------------------------- REST (navegador -> WP -> serviço)

	public static function rotas() {
		foreach ( array( 'inscrever', 'cancelar' ) as $acao ) {
			register_rest_route(
				'guiaastral/v1',
				'/push/' . $acao,
				array(
					'methods'             => 'POST',
					'callback'            => array( __CLASS__, 'rest_' . $acao ),
					'permission_callback' => '__return_true', // visitantes; limites abaixo
				)
			);
		}
	}

	private static function erro( $mensagem, $codigo = 400 ) {
		return new WP_REST_Response( array( 'mensagem' => $mensagem ), $codigo );
	}

	private static function limite_ip() {
		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
		$chave = 'guiaastral_push_' . substr( wp_hash( $ip ), 0, 20 );
		$vezes = (int) get_transient( $chave );
		if ( $vezes >= self::POR_IP_HORA ) {
			return false;
		}
		set_transient( $chave, $vezes + 1, HOUR_IN_SECONDS );
		return true;
	}

	private static function endpoint_valido( $url ) {
		return is_string( $url ) && strlen( $url ) < 1000 && 0 === strpos( $url, 'https://' );
	}

	public static function rest_inscrever( WP_REST_Request $pedido ) {
		$p = $pedido->get_json_params();
		if ( ! is_array( $p ) || ! self::endpoint_valido( $p['endpoint'] ?? '' ) || empty( $p['p256dh'] ) || empty( $p['auth'] ) ) {
			return self::erro( 'Assinatura de notificação inválida.' );
		}
		if ( ! self::limite_ip() ) {
			return self::erro( 'Muitas tentativas agora. Tente de novo mais tarde.', 429 );
		}
		$signo = sanitize_key( (string) ( $p['signo'] ?? '' ) );
		$dados = array(
			'endpoint'    => (string) $p['endpoint'],
			'p256dh'      => preg_replace( '/[^A-Za-z0-9_=-]/', '', (string) $p['p256dh'] ),
			'auth'        => preg_replace( '/[^A-Za-z0-9_=-]/', '', (string) $p['auth'] ),
			'signo'       => isset( GuiaAstral_Diario::SIGNOS[ $signo ] ) ? $signo : null,
			'diario'      => ! isset( $p['diario'] ) || (bool) $p['diario'],
			'origem'      => 'app' === ( $p['origem'] ?? '' ) ? 'app' : 'site',
			'boas_vindas' => ! isset( $p['boas_vindas'] ) || (bool) $p['boas_vindas'],
		);
		if ( ! empty( $p['antigo'] ) && self::endpoint_valido( $p['antigo'] ) ) {
			$dados['antigo'] = (string) $p['antigo'];
		}
		$r = GuiaAstral_Cliente::chamar( 'POST', '/push/inscrever', $dados );
		if ( ! $r['ok'] ) {
			if ( function_exists( 'wc_get_logger' ) ) {
				wc_get_logger()->warning( 'Notificações: ' . $r['mensagem'], array( 'source' => 'guiaastral' ) );
			}
			return self::erro( 'Não conseguimos ativar as notificações agora. Tente de novo em alguns minutos.', 422 === $r['codigo'] ? 422 : 503 );
		}
		return new WP_REST_Response( array( 'ok' => true ), 200 );
	}

	public static function rest_cancelar( WP_REST_Request $pedido ) {
		$p = $pedido->get_json_params();
		if ( ! is_array( $p ) || ! self::endpoint_valido( $p['endpoint'] ?? '' ) ) {
			return self::erro( 'Envio inválido.' );
		}
		if ( ! self::limite_ip() ) {
			return self::erro( 'Muitas tentativas agora. Tente de novo mais tarde.', 429 );
		}
		$r = GuiaAstral_Cliente::chamar( 'POST', '/push/cancelar', array( 'endpoint' => (string) $p['endpoint'] ) );
		return new WP_REST_Response( array( 'ok' => (bool) $r['ok'] ), $r['ok'] ? 200 : 503 );
	}

	// ---------------------------------------------------------------- painel

	public static function registrar() {
		register_setting(
			'guiaastral_app',
			self::OPCAO,
			array(
				'type'              => 'array',
				'sanitize_callback' => array( __CLASS__, 'limpar' ),
			)
		);
	}

	public static function limpar( $e ) {
		$e = is_array( $e ) ? $e : array();
		$pacote = preg_replace( '/[^a-z0-9_.]/', '', strtolower( (string) ( $e['pacote'] ?? '' ) ) );
		$link   = esc_url_raw( (string) ( $e['link_play'] ?? '' ) );
		if ( $link && 0 !== strpos( $link, 'https://play.google.com/' ) ) {
			$link = '';
		}
		do_action( 'litespeed_purge_all' ); // páginas em cache levam a opção nova
		return array(
			'loja'                 => in_array( $e['loja'] ?? '', array( 'vitrine', 'completa', 'esconder' ), true ) ? $e['loja'] : 'vitrine',
			'esconder_sexualidade' => empty( $e['esconder_sexualidade'] ) ? 0 : 1,
			'pacote'               => $pacote ?: self::PACOTE_PADRAO,
			'digitais'             => sanitize_textarea_field( (string) ( $e['digitais'] ?? '' ) ),
			'link_play'            => $link,
		);
	}

	public static function menu() {
		add_submenu_page( 'woocommerce', 'App e notificações', 'App e notificações', 'manage_woocommerce', 'guiaastral-app', array( __CLASS__, 'pagina' ) );
	}

	public static function scripts_admin( $tela ) {
		if ( false === strpos( (string) $tela, 'guiaastral-app' ) ) {
			return;
		}
		wp_enqueue_script( 'guiaastral-app', GUIAASTRAL_URL . 'assets/app.js', array(), GUIAASTRAL_VERSAO, true );
		wp_localize_script( 'guiaastral-app', 'GuiaAstralApp', array_merge( self::dados_js( self::opcoes() ), array( 'admin' => true ) ) );
	}

	public static function pagina() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			return;
		}
		$o      = self::opcoes();
		$aviso  = isset( $_GET['resultado'] ) ? sanitize_key( wp_unslash( $_GET['resultado'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		$msg    = isset( $_GET['msg'] ) ? sanitize_text_field( wp_unslash( $_GET['msg'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		$resumo = null;
		$r      = GuiaAstral_Cliente::chamar( 'GET', '/push/resumo', null, 10 );
		if ( $r['ok'] ) {
			$resumo = json_decode( $r['corpo'], true );
		}
		$chave = self::chave_publica();
		?>
		<div class="wrap">
			<h1>App e notificações</h1>
			<?php if ( 'ok' === $aviso ) : ?>
				<div class="notice notice-success"><p><?php echo esc_html( $msg ); ?></p></div>
			<?php elseif ( 'erro' === $aviso ) : ?>
				<div class="notice notice-error"><p>Não foi possível enviar: <?php echo esc_html( $msg ); ?></p></div>
			<?php endif; ?>

			<h2>Enviar uma notificação</h2>
			<?php if ( ! $r['ok'] ) : ?>
				<div class="notice notice-warning inline"><p>O serviço não respondeu: <?php echo esc_html( $r['mensagem'] ); ?>. Atualize o servidor (instalar.sh) se ainda não atualizou.</p></div>
			<?php elseif ( is_array( $resumo ) ) : ?>
				<p><strong><?php echo (int) $resumo['total']; ?></strong> aparelhos recebem notificações (<?php echo (int) $resumo['app']; ?> pelo app, o resto pelo navegador).
				Todo dia às 7h cada um recebe o horóscopo do seu signo automaticamente.</p>
			<?php endif; ?>
			<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>" id="ga-form-aviso">
				<input type="hidden" name="action" value="guiaastral_push_enviar">
				<input type="hidden" name="apenas" value="" id="ga-aviso-apenas">
				<?php wp_nonce_field( 'guiaastral_push_enviar' ); ?>
				<table class="form-table" role="presentation">
					<tr><th scope="row"><label for="ga-a-titulo">Título</label></th>
						<td><input type="text" id="ga-a-titulo" name="titulo" class="regular-text" maxlength="60" required placeholder="🌕 Lua cheia em Câncer hoje"></td></tr>
					<tr><th scope="row"><label for="ga-a-texto">Texto</label></th>
						<td><textarea id="ga-a-texto" name="texto" class="large-text" rows="3" maxlength="180" required placeholder="Dia de cuidar das emoções. Veja o que muda para o seu signo."></textarea>
						<p class="description">Até 180 caracteres. Frases curtas funcionam melhor.</p></td></tr>
					<tr><th scope="row"><label for="ga-a-url">Link ao tocar</label></th>
						<td><input type="text" id="ga-a-url" name="url" class="regular-text" value="/app/" placeholder="/app/">
						<p class="description">Uma página do site, por exemplo <code>/blog/lua-cheia-de-dezembro/</code> ou <code>/horoscopo/</code>.</p></td></tr>
					<tr><th scope="row"><label for="ga-a-signo">Para quem</label></th>
						<td><select id="ga-a-signo" name="signo">
							<option value="">Todos</option>
							<?php foreach ( GuiaAstral_Diario::SIGNOS as $chave_s => $info ) : ?>
								<option value="<?php echo esc_attr( $chave_s ); ?>">Só <?php echo esc_html( $info[0] ); ?><?php echo is_array( $resumo ) ? ' (' . (int) ( $resumo['por_signo'][ $chave_s ] ?? 0 ) . ')' : ''; ?></option>
							<?php endforeach; ?>
						</select></td></tr>
				</table>
				<p>
					<button type="submit" class="button button-primary" onclick="return confirm('Enviar esta notificação agora para todos os aparelhos escolhidos?');">Enviar notificação</button>
					<button type="button" class="button" id="ga-aviso-teste">Testar só neste navegador</button>
					<span id="ga-aviso-teste-msg"></span>
				</p>
			</form>

			<?php if ( is_array( $resumo ) && ! empty( $resumo['campanhas'] ) ) : ?>
				<h3>Últimos avisos</h3>
				<table class="widefat striped" style="max-width:900px">
					<thead><tr><th>Quando (UTC)</th><th>Título</th><th>Para</th><th>Entregues</th><th>Falhas</th><th>Aparelhos removidos</th></tr></thead>
					<tbody>
					<?php foreach ( $resumo['campanhas'] as $c ) : ?>
						<tr>
							<td><?php echo esc_html( str_replace( 'T', ' ', substr( $c['criado_em'], 0, 16 ) ) ); ?></td>
							<td><?php echo esc_html( $c['titulo'] ); ?></td>
							<td><?php echo esc_html( $c['signo'] ? ( GuiaAstral_Diario::SIGNOS[ $c['signo'] ][0] ?? $c['signo'] ) : 'Todos' ); ?></td>
							<td><?php echo $c['terminado'] ? (int) $c['enviados'] : 'enviando…'; ?></td>
							<td><?php echo (int) $c['falhas']; ?></td>
							<td><?php echo (int) $c['removidos']; ?></td>
						</tr>
					<?php endforeach; ?>
					</tbody>
				</table>
			<?php endif; ?>

			<hr>
			<h2>Configuração do app</h2>
			<form method="post" action="options.php">
				<?php settings_fields( 'guiaastral_app' ); ?>
				<table class="form-table" role="presentation">
					<tr><th scope="row">Produtos dentro do app</th>
						<td>
							<label><input type="radio" name="<?php echo esc_attr( self::OPCAO ); ?>[loja]" value="vitrine" <?php checked( $o['loja'], 'vitrine' ); ?>> <strong>Vitrine</strong>: mostra as leituras, sem preço nem botão de compra (recomendado para a Play Store)</label><br>
							<label><input type="radio" name="<?php echo esc_attr( self::OPCAO ); ?>[loja]" value="completa" <?php checked( $o['loja'], 'completa' ); ?>> <strong>Loja completa</strong>: preço, carrinho e pagamento dentro do app</label><br>
							<label><input type="radio" name="<?php echo esc_attr( self::OPCAO ); ?>[loja]" value="esconder" <?php checked( $o['loja'], 'esconder' ); ?>> <strong>Esconder</strong>: o app mostra só o conteúdo grátis</label>
							<p class="description">Vale só para quem abre pelo app Android. No site, tudo continua igual.</p>
						</td></tr>
					<tr><th scope="row">Mapa da Sexualidade</th>
						<td><label><input type="checkbox" name="<?php echo esc_attr( self::OPCAO ); ?>[esconder_sexualidade]" value="1" <?php checked( $o['esconder_sexualidade'], 1 ); ?>> Esconder dentro do app (produto 18+; recomendado para a classificação da Play Store)</label></td></tr>
					<tr><th scope="row"><label for="ga-app-pacote">Nome do pacote Android</label></th>
						<td><input type="text" id="ga-app-pacote" name="<?php echo esc_attr( self::OPCAO ); ?>[pacote]" class="regular-text" value="<?php echo esc_attr( $o['pacote'] ); ?>">
						<p class="description">O mesmo "Package ID" usado no PWABuilder. Padrão: <code><?php echo esc_html( self::PACOTE_PADRAO ); ?></code>.</p></td></tr>
					<tr><th scope="row"><label for="ga-app-digitais">Impressões digitais SHA-256</label></th>
						<td><textarea id="ga-app-digitais" name="<?php echo esc_attr( self::OPCAO ); ?>[digitais]" class="large-text code" rows="3" placeholder="AB:CD:12:..."><?php echo esc_textarea( $o['digitais'] ); ?></textarea>
						<p class="description">Cole aqui a do PWABuilder (arquivo assetlinks.json) e, depois, a da Play Console (Configuração &gt; Integridade do app &gt; Assinatura do app). Uma por linha. Sem isso o app abre com uma barra de endereço no topo.</p>
						<p class="description">Confira em: <a href="<?php echo esc_url( home_url( '/.well-known/assetlinks.json' ) ); ?>" target="_blank" rel="noopener"><?php echo esc_html( home_url( '/.well-known/assetlinks.json' ) ); ?></a></p></td></tr>
					<tr><th scope="row"><label for="ga-app-play">Link do app na Play Store</label></th>
						<td><input type="url" id="ga-app-play" name="<?php echo esc_attr( self::OPCAO ); ?>[link_play]" class="regular-text" value="<?php echo esc_attr( $o['link_play'] ); ?>" placeholder="https://play.google.com/store/apps/details?id=shop.guiaastral.app">
						<p class="description">Quando o app for publicado: a faixa dourada do topo do site troca "Em breve" por "Baixe o app" com este link.</p></td></tr>
				</table>
				<?php submit_button( 'Salvar configuração do app' ); ?>
			</form>

			<h2>Situação</h2>
			<ul style="list-style:disc;margin-left:20px">
				<li>Chave das notificações: <?php echo $chave ? '✅ recebida do serviço' : '❌ ainda não (atualize o servidor com o instalar.sh e recarregue esta página)'; ?></li>
				<li>Tela inicial do app: <a href="<?php echo esc_url( self::url_app() ); ?>" target="_blank" rel="noopener"><?php echo esc_html( self::url_app() ); ?></a></li>
				<li>Manifest: <a href="<?php echo esc_url( home_url( '/?guiaastral_manifest=1' ) ); ?>" target="_blank" rel="noopener">abrir</a></li>
			</ul>
		</div>
		<?php
	}

	public static function enviar_aviso() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			wp_die( 'Sem permissão.' );
		}
		check_admin_referer( 'guiaastral_push_enviar' );
		$titulo = isset( $_POST['titulo'] ) ? sanitize_text_field( wp_unslash( $_POST['titulo'] ) ) : '';
		$texto  = isset( $_POST['texto'] ) ? sanitize_textarea_field( wp_unslash( $_POST['texto'] ) ) : '';
		$url    = isset( $_POST['url'] ) ? esc_url_raw( wp_unslash( $_POST['url'] ), array( 'https' ) ) : '';
		$signo  = isset( $_POST['signo'] ) ? sanitize_key( wp_unslash( $_POST['signo'] ) ) : '';
		$apenas = isset( $_POST['apenas'] ) ? esc_url_raw( wp_unslash( $_POST['apenas'] ), array( 'https' ) ) : '';
		if ( isset( $_POST['url'] ) && 0 === strpos( wp_unslash( $_POST['url'] ), '/' ) ) { // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
			$url = '/' . ltrim( sanitize_text_field( wp_unslash( $_POST['url'] ) ), '/' );
		}
		$dados = array(
			'titulo' => mb_substr( $titulo, 0, 70 ),
			'texto'  => mb_substr( $texto, 0, 200 ),
			'url'    => $url,
			'signo'  => isset( GuiaAstral_Diario::SIGNOS[ $signo ] ) ? $signo : null,
		);
		if ( $apenas ) {
			$dados['apenas'] = $apenas;
		}
		$args = array( 'page' => 'guiaastral-app' );
		if ( '' === $titulo || '' === $texto ) {
			$args['resultado'] = 'erro';
			$args['msg']       = 'preencha o título e o texto.';
		} else {
			$r = GuiaAstral_Cliente::chamar( 'POST', '/push/enviar', $dados, 20 );
			if ( $r['ok'] ) {
				$corpo             = json_decode( $r['corpo'], true );
				$args['resultado'] = 'ok';
				$args['msg']       = sprintf( 'Notificação a caminho de %d aparelho(s). O resultado aparece em "Últimos avisos" em alguns segundos.', (int) ( $corpo['na_fila'] ?? 0 ) );
			} else {
				$args['resultado'] = 'erro';
				$args['msg']       = 404 === $r['codigo'] ? 'este navegador ainda não ativou as notificações. Clique de novo em "Testar só neste navegador" e permita.' : $r['mensagem'];
			}
		}
		if ( wp_doing_ajax() || ( isset( $_SERVER['HTTP_ACCEPT'] ) && false !== strpos( sanitize_text_field( wp_unslash( $_SERVER['HTTP_ACCEPT'] ) ), 'application/json' ) ) ) {
			wp_send_json( $args );
		}
		wp_safe_redirect( add_query_arg( $args, admin_url( 'admin.php' ) ) );
		exit;
	}
}
