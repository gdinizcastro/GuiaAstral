<?php
/**
 * Horóscopo do dia e "energias do dia".
 *
 * O conteúdo é calculado todo dia pelo serviço de mapas (GET /diario) e guardado aqui por
 * algumas horas. Nada precisa ser escrito à mão: virou o dia, o texto muda sozinho.
 *
 * Shortcodes:
 *   [guiaastral_energias]                 reflexão, cor da semana e do mês, número da sorte e fase da Lua
 *   [guiaastral_horoscopo]                os 12 signos com o resumo do dia (página /horoscopo/)
 *   [guiaastral_horoscopo signo="aries"]  previsão completa de um signo (páginas /horoscopo/aries/ etc.)
 *
 * As páginas /horoscopo/ e /horoscopo/<signo>/ são criadas sozinhas na primeira vez que o
 * painel abre depois de instalar esta versão do plugin.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Diario {

	const FUSO          = 'America/Sao_Paulo';
	const OPCAO_PAGINAS = 'guiaastral_paginas_horoscopo';
	const META_SIGNO    = '_guiaastral_signo';

	/** chave => [nome, símbolo, datas] */
	const SIGNOS = array(
		'aries'       => array( 'Áries', '♈', '21/3 a 19/4' ),
		'touro'       => array( 'Touro', '♉', '20/4 a 20/5' ),
		'gemeos'      => array( 'Gêmeos', '♊', '21/5 a 20/6' ),
		'cancer'      => array( 'Câncer', '♋', '21/6 a 22/7' ),
		'leao'        => array( 'Leão', '♌', '23/7 a 22/8' ),
		'virgem'      => array( 'Virgem', '♍', '23/8 a 22/9' ),
		'libra'       => array( 'Libra', '♎', '23/9 a 22/10' ),
		'escorpiao'   => array( 'Escorpião', '♏', '23/10 a 21/11' ),
		'sagitario'   => array( 'Sagitário', '♐', '22/11 a 21/12' ),
		'capricornio' => array( 'Capricórnio', '♑', '22/12 a 19/1' ),
		'aquario'     => array( 'Aquário', '♒', '20/1 a 18/2' ),
		'peixes'      => array( 'Peixes', '♓', '19/2 a 20/3' ),
	);

	public static function iniciar() {
		add_shortcode( 'guiaastral_energias', array( __CLASS__, 'shortcode_energias' ) );
		add_shortcode( 'guiaastral_horoscopo', array( __CLASS__, 'shortcode_horoscopo' ) );
		add_action( 'admin_init', array( __CLASS__, 'criar_paginas' ) );
		add_action( 'wp_head', array( __CLASS__, 'meta_descricao' ), 1 );
	}

	// ---------------------------------------------------------------- dados

	/** Data de hoje no horário de Brasília (AAAA-MM-DD). */
	public static function hoje() {
		return ( new DateTimeImmutable( 'now', new DateTimeZone( self::FUSO ) ) )->format( 'Y-m-d' );
	}

	/** Segundos até a meia-noite de Brasília (para o cache das páginas). */
	private static function segundos_ate_meia_noite() {
		$agora  = new DateTimeImmutable( 'now', new DateTimeZone( self::FUSO ) );
		$amanha = $agora->modify( 'tomorrow' );
		return max( 60, $amanha->getTimestamp() - $agora->getTimestamp() + 30 );
	}

	/**
	 * Conteúdo de hoje, vindo do serviço (guardado 3 horas). Null se o serviço não respondeu.
	 *
	 * @return array|null
	 */
	public static function dados() {
		static $memoria = null;
		if ( null !== $memoria ) {
			return $memoria ?: null;
		}
		$dia   = self::hoje();
		$chave = 'guiaastral_diario_' . $dia;
		$cache = get_transient( $chave );
		if ( is_array( $cache ) ) {
			$memoria = $cache;
			return $cache;
		}
		if ( 'erro' === $cache || '' === GuiaAstral_Config::url_servico() ) {
			$memoria = false;
			return null;
		}
		$url      = GuiaAstral_Config::url_servico() . '/diario?data=' . rawurlencode( $dia );
		$resposta = wp_remote_get( $url, array( 'timeout' => 20 ) );
		$dados    = null;
		if ( is_wp_error( $resposta ) ) {
			$erro = 'Sem resposta de ' . $url . ': ' . $resposta->get_error_message();
		} else {
			$codigo = (int) wp_remote_retrieve_response_code( $resposta );
			$corpo  = (string) wp_remote_retrieve_body( $resposta );
			$dados  = json_decode( $corpo, true );
			if ( 200 !== $codigo ) {
				$erro = sprintf( '%s respondeu %d: %s', $url, $codigo, mb_substr( wp_strip_all_tags( $corpo ), 0, 200 ) );
			} elseif ( ! is_array( $dados ) ) {
				$erro = sprintf( 'Resposta de %s não é JSON (%s): %s', $url, json_last_error_msg(), mb_substr( wp_strip_all_tags( $corpo ), 0, 200 ) );
			} elseif ( ( $dados['data'] ?? '' ) !== $dia || empty( $dados['signos'] ) ) {
				$erro = sprintf( 'Resposta de %s sem os signos de %s.', $url, $dia );
			}
		}
		if ( isset( $erro ) ) {
			// Guarda o motivo (mostrado só para administradores) e tenta de novo em 1 minuto.
			update_option( 'guiaastral_diario_erro', current_time( 'mysql' ) . ' · ' . $erro, false );
			set_transient( $chave, 'erro', MINUTE_IN_SECONDS );
			$memoria = false;
			return null;
		}
		set_transient( $chave, $dados, min( 3 * HOUR_IN_SECONDS, self::segundos_ate_meia_noite() ) );
		$memoria = $dados;
		return $dados;
	}

	/** Avisa o LiteSpeed Cache (se instalado) para não guardar a página depois da meia-noite. */
	private static function limitar_cache() {
		do_action( 'litespeed_control_set_ttl', self::segundos_ate_meia_noite() );
	}

	private static function carregar_estilo() {
		wp_enqueue_style( 'guiaastral-diario', GUIAASTRAL_URL . 'assets/diario.css', array(), GUIAASTRAL_VERSAO );
	}

	private static function indisponivel() {
		// Sem conteúdo: o LiteSpeed Cache não deve guardar esta página.
		do_action( 'litespeed_control_set_nocache', 'guiaastral: horóscopo indisponível' );
		$html = '<p class="ga-diario-aviso">O céu de hoje está sendo calculado. Volte em alguns minutos. ✨</p>';
		if ( current_user_can( 'manage_options' ) ) {
			$motivo = '' === GuiaAstral_Config::url_servico()
				? 'O endereço do serviço não está preenchido em WooCommerce > GuiaAstral.'
				: (string) get_option( 'guiaastral_diario_erro', 'sem detalhes' );
			$html  .= '<p class="ga-diario-aviso"><small>Só administradores veem isto. Motivo: ' . esc_html( $motivo ) . '</small></p>';
		}
		return $html;
	}

	// ---------------------------------------------------------------- desenho da Lua

	/**
	 * Lua desenhada em SVG, vista do hemisfério sul (no Brasil, a Lua crescente tem o lado
	 * iluminado à esquerda).
	 *
	 * @param int  $iluminacao Porcentagem iluminada (0 a 100).
	 * @param bool $crescendo  Se a Lua está crescendo.
	 */
	public static function svg_lua( $iluminacao, $crescendo, $tamanho = 64 ) {
		$k  = max( 0, min( 100, (int) $iluminacao ) ) / 100;
		$r  = 30;
		$c  = 32;
		$rx = round( $r * abs( 1 - 2 * $k ), 2 );
		// Lado iluminado à esquerda; o terminador curva para a esquerda (crescente) ou direita (gibosa).
		$varredura = $k < 0.5 ? 1 : 0;
		$caminho   = sprintf( 'M%1$d %2$d A%3$d %3$d 0 0 0 %1$d %4$d A%5$s %3$d 0 0 %6$d %1$d %2$d Z', $c, $c - $r, $r, $c + $r, $rx, $varredura );
		$espelho   = $crescendo ? '' : sprintf( ' transform="translate(%d 0) scale(-1 1)"', 2 * $c );
		$luz       = $k >= 0.99 ? sprintf( '<circle cx="%1$d" cy="%1$d" r="%2$d" fill="url(#ga-lua-luz)"/>', $c, $r ) : ( $k <= 0.01 ? '' : '<path d="' . $caminho . '" fill="url(#ga-lua-luz)"' . $espelho . '/>' );
		return sprintf(
			'<svg class="ga-lua-svg" width="%1$d" height="%1$d" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><defs><radialGradient id="ga-lua-luz" cx="40%%" cy="35%%" r="75%%"><stop offset="0" stop-color="#FFF8E7"/><stop offset="1" stop-color="#E8D6A8"/></radialGradient></defs><circle cx="%2$d" cy="%2$d" r="%3$d" fill="#2A3352" stroke="#DFB365" stroke-opacity=".5"/>%4$s</svg>',
			(int) $tamanho,
			$c,
			$r,
			$luz
		);
	}

	// ---------------------------------------------------------------- [guiaastral_energias]

	private static function cartao_cor( $rotulo, $cor ) {
		if ( empty( $cor['hex'] ) ) {
			return '';
		}
		return sprintf(
			'<div class="ga-cartao"><p class="ga-rotulo">%1$s</p><span class="ga-amostra" style="background:%2$s" aria-hidden="true"></span><p class="ga-destaque">%3$s</p>%4$s</div>',
			esc_html( $rotulo ),
			esc_attr( preg_match( '/^#[0-9A-Fa-f]{6}$/', $cor['hex'] ) ? $cor['hex'] : '#DFB365' ),
			esc_html( $cor['nome'] ),
			empty( $cor['texto'] ) ? '' : '<p class="has-pequeno-font-size">' . esc_html( $cor['texto'] ) . '</p>'
		);
	}

	public static function shortcode_energias( $atts ) {
		$atts = shortcode_atts(
			array(
				'estreito'     => '',
				'receba_link'  => home_url( '/#mapa-gratis' ),
				'receba_texto' => 'Horóscopo e reflexão do dia no seu e-mail ou WhatsApp, de graça.',
			),
			$atts,
			'guiaastral_energias'
		);
		self::carregar_estilo();
		self::limitar_cache();
		$d = self::dados();
		if ( ! $d ) {
			return self::indisponivel();
		}
		$lua    = $d['lua'];
		$numero = $d['numero'];
		$fase   = $lua['fase'];
		if ( ! empty( $lua['fase_exata'] ) ) {
			$fase_linha = sprintf( '%s hoje, às %s.', $lua['fase_exata']['nome'], $lua['fase_exata']['hora'] );
		} else {
			$fase_linha = sprintf( 'Lua em %s, %d%% iluminada.', $lua['signo'], (int) $lua['iluminacao'] );
		}

		ob_start();
		?>
		<div class="<?php echo $atts['estreito'] ? 'ga-diario-grade ga-diario-estreito' : 'wp-block-group alignwide ga-grade-energias ga-diario-grade'; ?>">
			<?php if ( ! empty( $d['reflexao'] ) ) : ?>
			<div class="ga-cartao ga-reflexao ga-dupla">
				<p class="ga-rotulo">Reflexão do dia</p>
				<p class="ga-frase"><?php echo esc_html( $d['reflexao'] ); ?></p>
			</div>
			<?php endif; ?>
			<?php echo self::cartao_cor( 'Cor da semana', $d['cor_semana'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
			<div class="ga-cartao">
				<p class="ga-rotulo">Número da sorte</p>
				<p class="ga-numero"><?php echo esc_html( $numero['numero'] ); ?></p>
				<?php if ( ! empty( $numero['texto'] ) ) : ?>
				<p class="has-pequeno-font-size"><?php echo esc_html( $numero['texto'] ); ?></p>
				<?php endif; ?>
			</div>
			<div class="ga-cartao">
				<p class="ga-rotulo">Fase da Lua</p>
				<?php echo self::svg_lua( $lua['iluminacao'], $lua['crescendo'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
				<p class="ga-destaque"><?php echo esc_html( $fase ); ?></p>
				<p class="has-pequeno-font-size"><?php echo esc_html( $fase_linha . ( empty( $lua['dica'] ) ? '' : ' ' . $lua['dica'] ) ); ?></p>
			</div>
			<?php echo self::cartao_cor( 'Cor do mês', $d['cor_mes'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
			<div class="ga-cartao ga-receba ga-dupla">
				<div>
					<p class="ga-rotulo">Receba todo dia</p>
					<p><?php echo esc_html( $atts['receba_texto'] ); ?></p>
				</div>
				<div class="wp-block-buttons"><div class="wp-block-button ga-botao-azul"><a class="wp-block-button__link wp-element-button" href="<?php echo esc_url( $atts['receba_link'] ); ?>">Quero receber</a></div></div>
			</div>
		</div>
		<?php
		return ob_get_clean();
	}

	// ---------------------------------------------------------------- [guiaastral_horoscopo]

	private static function url_signo( $chave ) {
		return home_url( '/horoscopo/' . $chave . '/' );
	}

	/** Primeira frase de um texto (para os resumos da página com os 12 signos). */
	private static function primeira_frase( $texto ) {
		if ( preg_match( '/^.+?[.!?](?=\s|$)/u', (string) $texto, $m ) ) {
			return $m[0];
		}
		return (string) $texto;
	}

	private static function linha_do_ceu( $d ) {
		$lua   = $d['lua'];
		$linha = sprintf( '%s, %s · Lua em %s · %s', ucfirst( $d['dia_semana'] ), $d['data_extenso'], $lua['signo'], $lua['fase'] );
		return $linha;
	}

	private static function oferta_url() {
		foreach ( GuiaAstral_Config::produtos() as $id ) {
			if ( 'publish' === get_post_status( $id ) ) {
				return get_permalink( $id );
			}
		}
		return home_url( '/' );
	}

	public static function shortcode_horoscopo( $atts ) {
		$atts = shortcode_atts( array( 'signo' => '' ), $atts, 'guiaastral_horoscopo' );
		self::carregar_estilo();
		self::limitar_cache();
		$d = self::dados();
		if ( ! $d ) {
			return self::indisponivel();
		}
		$chave = sanitize_key( $atts['signo'] );
		if ( '' === $chave ) {
			return self::todos_os_signos( $d );
		}
		foreach ( $d['signos'] as $s ) {
			if ( $s['chave'] === $chave ) {
				return self::um_signo( $d, $s );
			}
		}
		return '';
	}

	private static function todos_os_signos( $d ) {
		ob_start();
		?>
		<div class="ga-horoscopo ga-horoscopo-todos">
			<p class="ga-horoscopo-data"><?php echo esc_html( self::linha_do_ceu( $d ) ); ?></p>
			<p class="ga-horoscopo-intro">Escolha o seu signo solar e veja a previsão completa de hoje para o dia, o amor e o trabalho. As previsões mudam todo dia, conforme o movimento da Lua e dos planetas.</p>
			<div class="ga-horoscopo-lista">
				<?php foreach ( $d['signos'] as $s ) : ?>
				<a class="ga-horoscopo-item" href="<?php echo esc_url( self::url_signo( $s['chave'] ) ); ?>">
					<span class="ga-signo-glifo" aria-hidden="true"><?php echo esc_html( self::SIGNOS[ $s['chave'] ][1] ?? '' ); ?>&#xFE0E;</span>
					<span class="ga-horoscopo-item-texto">
						<strong><?php echo esc_html( $s['nome'] ); ?></strong>
						<span class="ga-signo-datas"><?php echo esc_html( $s['datas'] ); ?></span>
						<?php if ( ! empty( $s['geral'] ) ) : ?>
						<span class="ga-horoscopo-resumo"><?php echo esc_html( self::primeira_frase( $s['geral'] ) ); ?></span>
						<?php endif; ?>
						<span class="ga-signo-link">Ler a previsão completa ›</span>
					</span>
				</a>
				<?php endforeach; ?>
			</div>
		</div>
		<?php
		echo '<h2 class="ga-horoscopo-titulo">As energias do dia</h2>';
		echo self::shortcode_energias( array( 'estreito' => '1' ) ); // phpcs:ignore WordPress.Security.EscapeOutput
		return ob_get_clean();
	}

	private static function um_signo( $d, $s ) {
		$secoes = array(
			'Panorama do dia'   => $s['geral'],
			'Amor e relações'   => $s['amor'],
			'Trabalho e energia' => $s['trabalho'],
		);
		$lua = $d['lua'];
		ob_start();
		?>
		<div class="ga-horoscopo ga-horoscopo-signo">
			<div class="ga-horoscopo-topo">
				<span class="ga-signo-glifo" aria-hidden="true"><?php echo esc_html( self::SIGNOS[ $s['chave'] ][1] ?? '' ); ?>&#xFE0E;</span>
				<div>
					<p class="ga-horoscopo-data"><?php echo esc_html( ucfirst( $d['dia_semana'] ) . ', ' . $d['data_extenso'] ); ?></p>
					<p class="ga-horoscopo-sub"><?php echo esc_html( sprintf( '%s · %s · signo de %s', $s['nome'], $s['datas'], $s['elemento'] ) ); ?></p>
				</div>
			</div>

			<?php foreach ( $s['destaques'] as $destaque ) : ?>
			<p class="ga-horoscopo-destaque"><?php echo esc_html( $destaque ); ?></p>
			<?php endforeach; ?>

			<?php foreach ( $secoes as $titulo => $texto ) : ?>
				<?php if ( ! empty( $texto ) ) : ?>
			<h2 class="ga-horoscopo-titulo"><?php echo esc_html( $titulo ); ?></h2>
			<p><?php echo esc_html( $texto ); ?></p>
				<?php endif; ?>
			<?php endforeach; ?>

			<?php if ( ! empty( $s['conselho'] ) ) : ?>
			<blockquote class="ga-horoscopo-conselho"><p class="ga-rotulo">Conselho do dia</p><p><?php echo esc_html( $s['conselho'] ); ?></p></blockquote>
			<?php endif; ?>

			<div class="ga-horoscopo-mini">
				<div class="ga-cartao"><p class="ga-rotulo">Número da sorte</p><p class="ga-numero"><?php echo esc_html( $s['numero_sorte'] ); ?></p></div>
				<div class="ga-cartao"><p class="ga-rotulo">Cor do dia</p><?php if ( ! empty( $s['cor_hex'] ) && preg_match( '/^#[0-9A-Fa-f]{6}$/', $s['cor_hex'] ) ) : ?><span class="ga-amostra" style="background:<?php echo esc_attr( $s['cor_hex'] ); ?>" aria-hidden="true"></span><?php endif; ?><p class="ga-destaque"><?php echo esc_html( $s['cor'] ); ?></p></div>
				<div class="ga-cartao"><p class="ga-rotulo">Lua de hoje</p><?php echo self::svg_lua( $lua['iluminacao'], $lua['crescendo'], 48 ); // phpcs:ignore WordPress.Security.EscapeOutput ?><p class="ga-destaque"><?php echo esc_html( $lua['fase'] ); ?></p><p class="has-pequeno-font-size"><?php echo esc_html( 'Em ' . $lua['signo'] ); ?></p></div>
			</div>

			<div class="ga-horoscopo-chamada">
				<p class="ga-rotulo">Vá além do signo solar</p>
				<p>O horóscopo fala do seu signo solar. No seu mapa astral, a Lua, o Ascendente e cada planeta estão em um signo, e é essa combinação que faz de você uma pessoa única no céu.</p>
				<div class="wp-block-buttons">
					<div class="wp-block-button ga-botao"><a class="wp-block-button__link wp-element-button" href="<?php echo esc_url( home_url( '/#mapa-gratis' ) ); ?>">Fazer meu mapa grátis</a></div>
					<div class="wp-block-button is-style-outline"><a class="wp-block-button__link wp-element-button" href="<?php echo esc_url( self::oferta_url() ); ?>">Ver o mapa completo</a></div>
				</div>
			</div>

			<h2 class="ga-horoscopo-titulo">Horóscopo de hoje dos outros signos</h2>
			<nav class="ga-horoscopo-outros" aria-label="Outros signos">
				<?php foreach ( self::SIGNOS as $chave => $info ) : ?>
					<?php if ( $chave !== $s['chave'] ) : ?>
				<a href="<?php echo esc_url( self::url_signo( $chave ) ); ?>"><span aria-hidden="true"><?php echo esc_html( $info[1] ); ?>&#xFE0E;</span> <?php echo esc_html( $info[0] ); ?></a>
					<?php endif; ?>
				<?php endforeach; ?>
			</nav>
		</div>
		<?php
		return ob_get_clean();
	}

	// ---------------------------------------------------------------- páginas e SEO

	/** Cria /horoscopo/ e as 12 páginas de signo, uma vez (não mexe em páginas que já existem). */
	public static function criar_paginas() {
		if ( '1' === get_option( self::OPCAO_PAGINAS ) || ! current_user_can( 'publish_pages' ) ) {
			return;
		}
		$pai = get_page_by_path( 'horoscopo' );
		if ( ! $pai ) {
			$pai_id = wp_insert_post(
				array(
					'post_type'    => 'page',
					'post_status'  => 'publish',
					'post_title'   => 'Horóscopo do dia',
					'post_name'    => 'horoscopo',
					'post_content' => "<!-- wp:shortcode -->\n[guiaastral_horoscopo]\n<!-- /wp:shortcode -->",
				)
			);
		} else {
			$pai_id = $pai->ID;
		}
		if ( ! $pai_id || is_wp_error( $pai_id ) ) {
			return;
		}
		foreach ( self::SIGNOS as $chave => $info ) {
			if ( get_page_by_path( 'horoscopo/' . $chave ) ) {
				continue;
			}
			$id = wp_insert_post(
				array(
					'post_type'    => 'page',
					'post_status'  => 'publish',
					'post_parent'  => $pai_id,
					'post_title'   => 'Horóscopo de ' . $info[0] . ' hoje',
					'post_name'    => $chave,
					'post_content' => "<!-- wp:shortcode -->\n[guiaastral_horoscopo signo=\"{$chave}\"]\n<!-- /wp:shortcode -->",
				)
			);
			if ( $id && ! is_wp_error( $id ) ) {
				update_post_meta( $id, self::META_SIGNO, $chave );
			}
		}
		update_post_meta( $pai_id, self::META_SIGNO, 'todos' );
		update_option( self::OPCAO_PAGINAS, '1', false );
	}

	/** Descrição para o Google nas páginas do horóscopo (só se não houver plugin de SEO). */
	public static function meta_descricao() {
		if ( ! is_page() || defined( 'WPSEO_VERSION' ) || defined( 'RANK_MATH_VERSION' ) || defined( 'AIOSEO_VERSION' ) || defined( 'SEOPRESS_VERSION' ) ) {
			return;
		}
		$signo = get_post_meta( get_queried_object_id(), self::META_SIGNO, true );
		if ( 'todos' === $signo ) {
			$texto = 'Horóscopo do dia grátis para os 12 signos: previsões de hoje para amor e trabalho, fase da Lua, número da sorte e reflexão do dia.';
		} elseif ( isset( self::SIGNOS[ $signo ] ) ) {
			$info  = self::SIGNOS[ $signo ];
			$texto = sprintf( 'Horóscopo de %1$s hoje (%2$s): previsão do dia para amor e trabalho, conselho, número da sorte e cor do dia. Atualizado todo dia.', $info[0], $info[2] );
		} else {
			return;
		}
		echo '<meta name="description" content="' . esc_attr( $texto ) . '">' . "\n";
	}
}
