<?php
/**
 * Conteúdo do site cadastrado pelo painel: depoimentos ("O que os clientes dizem") e
 * logos de "Fomos destaque na mídia".
 *
 * Shortcodes usados pelo tema: [guiaastral_depoimentos] e [guiaastral_midia].
 * Sem nenhum item cadastrado, os shortcodes devolvem só uma marca vazia e o tema esconde a seção.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Conteudo {

	const TIPO_DEPOIMENTO = 'ga_depoimento';
	const TIPO_MIDIA      = 'ga_midia';

	public static function iniciar() {
		add_action( 'init', array( __CLASS__, 'registrar_tipos' ) );
		add_action( 'add_meta_boxes', array( __CLASS__, 'caixas' ) );
		add_action( 'save_post_' . self::TIPO_DEPOIMENTO, array( __CLASS__, 'salvar_depoimento' ) );
		add_action( 'save_post_' . self::TIPO_MIDIA, array( __CLASS__, 'salvar_midia' ) );
		add_shortcode( 'guiaastral_depoimentos', array( __CLASS__, 'shortcode_depoimentos' ) );
		add_shortcode( 'guiaastral_midia', array( __CLASS__, 'shortcode_midia' ) );

		// Lista do painel: aviso de exemplo.
		add_filter( 'manage_' . self::TIPO_DEPOIMENTO . '_posts_columns', array( __CLASS__, 'colunas_depoimento' ) );
		add_action( 'manage_' . self::TIPO_DEPOIMENTO . '_posts_custom_column', array( __CLASS__, 'coluna_depoimento' ), 10, 2 );
		add_action( 'admin_notices', array( __CLASS__, 'aviso_exemplos' ) );
		add_action( 'admin_init', array( __CLASS__, 'criar_exemplos' ) );
		add_action(
			'admin_head',
			function () {
				echo '<style>.column-ga_exemplo{width:230px}.ga-exemplo-etiqueta{display:inline-block;background:#fff3cd;color:#7a5b00;border:1px solid #f0d27a;border-radius:4px;padding:2px 8px;font-size:12px}</style>';
			}
		);
	}

	public static function registrar_tipos() {
		register_post_type(
			self::TIPO_DEPOIMENTO,
			array(
				'labels'              => array(
					'name'          => 'Depoimentos',
					'singular_name' => 'Depoimento',
					'menu_name'     => 'Depoimentos',
					'add_new'       => 'Adicionar depoimento',
					'add_new_item'  => 'Adicionar depoimento',
					'edit_item'     => 'Editar depoimento',
					'all_items'     => 'Todos os depoimentos',
					'search_items'  => 'Buscar depoimentos',
					'not_found'     => 'Nenhum depoimento cadastrado.',
				),
				'public'              => false,
				'show_ui'             => true,
				'show_in_menu'        => true,
				'show_in_rest'        => false,
				'exclude_from_search' => true,
				'menu_position'       => 26,
				'menu_icon'           => 'dashicons-format-quote',
				'supports'            => array( 'title', 'page-attributes' ),
				'capability_type'     => 'post',
			)
		);
		register_post_type(
			self::TIPO_MIDIA,
			array(
				'labels'              => array(
					'name'                  => 'Mídia (logos)',
					'singular_name'         => 'Logo de mídia',
					'menu_name'             => 'Destaque na mídia',
					'add_new'               => 'Adicionar logo',
					'add_new_item'          => 'Adicionar logo',
					'edit_item'             => 'Editar logo',
					'all_items'             => 'Todos os logos',
					'not_found'             => 'Nenhum logo cadastrado.',
					'featured_image'        => 'Logo (imagem)',
					'set_featured_image'    => 'Escolher o logo',
					'remove_featured_image' => 'Remover o logo',
					'use_featured_image'    => 'Usar como logo',
				),
				'public'              => false,
				'show_ui'             => true,
				'show_in_menu'        => true,
				'show_in_rest'        => false,
				'exclude_from_search' => true,
				'menu_position'       => 27,
				'menu_icon'           => 'dashicons-megaphone',
				'supports'            => array( 'title', 'thumbnail', 'page-attributes' ),
				'capability_type'     => 'post',
			)
		);
	}

	// ---------- Caixas de edição ----------

	public static function caixas() {
		add_meta_box( 'ga_depoimento_dados', 'Depoimento', array( __CLASS__, 'caixa_depoimento' ), self::TIPO_DEPOIMENTO, 'normal', 'high' );
		add_meta_box( 'ga_midia_dados', 'Link do veículo (opcional)', array( __CLASS__, 'caixa_midia' ), self::TIPO_MIDIA, 'normal', 'high' );
	}

	public static function caixa_depoimento( $post ) {
		wp_nonce_field( 'ga_depoimento', 'ga_depoimento_nonce' );
		$texto   = get_post_meta( $post->ID, '_ga_texto', true );
		$detalhe = get_post_meta( $post->ID, '_ga_detalhe', true );
		$nota    = (int) get_post_meta( $post->ID, '_ga_nota', true );
		$nota    = $nota ? $nota : 5;
		if ( get_post_meta( $post->ID, '_ga_exemplo', true ) ) {
			echo '<p style="background:#fff3cd;border:1px solid #f0d27a;padding:8px 12px;border-radius:4px"><strong>Depoimento de exemplo (fictício).</strong> Foi criado só para preencher o espaço. Quando tiver depoimentos reais, mande este para a lixeira.</p>';
		}
		?>
		<p><label for="ga_texto"><strong>O que o cliente disse</strong></label></p>
		<p><textarea id="ga_texto" name="ga_texto" rows="5" maxlength="500" style="width:100%"><?php echo esc_textarea( $texto ); ?></textarea></p>
		<p><label for="ga_detalhe"><strong>Cidade e produto</strong> (aparece embaixo do nome)</label></p>
		<p><input type="text" id="ga_detalhe" name="ga_detalhe" maxlength="120" style="width:100%" value="<?php echo esc_attr( $detalhe ); ?>" placeholder="Belo Horizonte · comprou o Mapa Astral Completo"></p>
		<p><label for="ga_nota"><strong>Nota</strong></label>
			<select id="ga_nota" name="ga_nota">
				<?php for ( $i = 5; $i >= 1; $i-- ) : ?>
					<option value="<?php echo esc_attr( $i ); ?>" <?php selected( $nota, $i ); ?>><?php echo esc_html( str_repeat( '★', $i ) ); ?></option>
				<?php endfor; ?>
			</select></p>
		<p class="description">O título lá em cima é o nome do cliente. Para mudar a ordem, use a caixa "Ordem" ao lado (número menor aparece primeiro).</p>
		<?php
	}

	public static function caixa_midia( $post ) {
		wp_nonce_field( 'ga_midia', 'ga_midia_nonce' );
		$link = get_post_meta( $post->ID, '_ga_link', true );
		?>
		<p><label for="ga_link">Se quiser, informe o endereço da matéria ou do site do veículo. O logo passa a abrir esse link.</label></p>
		<p><input type="url" id="ga_link" name="ga_link" style="width:100%" value="<?php echo esc_attr( $link ); ?>" placeholder="https://"></p>
		<p class="description">O título lá em cima é o nome do veículo (usado como texto alternativo do logo). Escolha o logo na caixa "Logo (imagem)" ao lado. Para mudar a ordem, use a caixa "Ordem".</p>
		<?php
	}

	private static function pode_salvar( $post_id, $campo, $acao ) {
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return false;
		}
		if ( ! isset( $_POST[ $campo ] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST[ $campo ] ) ), $acao ) ) {
			return false;
		}
		return current_user_can( 'edit_post', $post_id );
	}

	public static function salvar_depoimento( $post_id ) {
		if ( ! self::pode_salvar( $post_id, 'ga_depoimento_nonce', 'ga_depoimento' ) ) {
			return;
		}
		update_post_meta( $post_id, '_ga_texto', sanitize_textarea_field( wp_unslash( $_POST['ga_texto'] ?? '' ) ) );
		update_post_meta( $post_id, '_ga_detalhe', sanitize_text_field( wp_unslash( $_POST['ga_detalhe'] ?? '' ) ) );
		update_post_meta( $post_id, '_ga_nota', max( 1, min( 5, absint( $_POST['ga_nota'] ?? 5 ) ) ) );
	}

	public static function salvar_midia( $post_id ) {
		if ( ! self::pode_salvar( $post_id, 'ga_midia_nonce', 'ga_midia' ) ) {
			return;
		}
		update_post_meta( $post_id, '_ga_link', esc_url_raw( wp_unslash( $_POST['ga_link'] ?? '' ) ) );
	}

	// ---------- Lista do painel ----------

	public static function colunas_depoimento( $colunas ) {
		$colunas['ga_exemplo'] = 'Situação';
		return $colunas;
	}

	public static function coluna_depoimento( $coluna, $post_id ) {
		if ( 'ga_exemplo' === $coluna && get_post_meta( $post_id, '_ga_exemplo', true ) ) {
			echo '<span class="ga-exemplo-etiqueta">EXEMPLO fictício: pode excluir</span>';
		}
	}

	public static function aviso_exemplos() {
		$tela = function_exists( 'get_current_screen' ) ? get_current_screen() : null;
		if ( ! $tela || 'edit-' . self::TIPO_DEPOIMENTO !== $tela->id ) {
			return;
		}
		$q = new WP_Query(
			array(
				'post_type'      => self::TIPO_DEPOIMENTO,
				'post_status'    => array( 'publish', 'draft' ),
				'meta_key'       => '_ga_exemplo', // phpcs:ignore WordPress.DB.SlowDBQuery
				'meta_value'     => '1', // phpcs:ignore WordPress.DB.SlowDBQuery
				'posts_per_page' => 1,
				'fields'         => 'ids',
			)
		);
		if ( $q->have_posts() ) {
			echo '<div class="notice notice-warning"><p><strong>Atenção:</strong> os depoimentos marcados como “EXEMPLO fictício” estão aparecendo no site só para preencher o espaço. Cadastre os reais e mande os de exemplo para a lixeira.</p></div>';
		}
	}

	/** Cria 4 depoimentos de exemplo uma única vez (se você apagar, eles não voltam). */
	public static function criar_exemplos() {
		if ( get_option( 'guiaastral_depoimentos_exemplo' ) || ! current_user_can( 'manage_options' ) ) {
			return;
		}
		update_option( 'guiaastral_depoimentos_exemplo', 1 );
		if ( wp_count_posts( self::TIPO_DEPOIMENTO )->publish > 0 ) {
			return;
		}
		$exemplos = array(
			array( 'Mariana S.', 'Fiquei arrepiada de tão certeiro. Eu nunca tinha entendido por que sou tão intensa nos relacionamentos, e o mapa explicou com muito carinho. Valeu cada centavo.', 'Belo Horizonte · comprou o Mapa Astral Completo' ),
			array( 'Rafael T.', 'Fizemos a sinastria eu e minha namorada e passamos a noite lendo e rindo. Ajudou a gente a conversar sobre coisas que sempre evitávamos.', 'Curitiba · fez a Sinastria Amorosa' ),
			array( 'Camila R.', 'Eu estava perdida no começo do ano e o PDF da Revolução Solar me deu um norte. A linguagem é simples, o material é lindo e muito bem explicado.', 'Recife · comprou a Revolução Solar' ),
			array( 'Juliana A.', 'Adorei ver mês a mês o que esperar do ano. Usei as Previsões para organizar meus planos e chegou no e-mail em poucos minutos.', 'Porto Alegre · comprou as Previsões do Ano' ),
		);
		foreach ( $exemplos as $i => $e ) {
			$id = wp_insert_post(
				array(
					'post_type'   => self::TIPO_DEPOIMENTO,
					'post_status' => 'publish',
					'post_title'  => $e[0],
					'menu_order'  => $i + 1,
				)
			);
			if ( $id && ! is_wp_error( $id ) ) {
				update_post_meta( $id, '_ga_texto', $e[1] );
				update_post_meta( $id, '_ga_detalhe', $e[2] );
				update_post_meta( $id, '_ga_nota', 5 );
				update_post_meta( $id, '_ga_exemplo', 1 );
			}
		}
	}

	// ---------- Shortcodes ----------

	private static function itens( $tipo, $limite ) {
		return get_posts(
			array(
				'post_type'      => $tipo,
				'post_status'    => 'publish',
				'numberposts'    => $limite,
				'orderby'        => array(
					'menu_order' => 'ASC',
					'date'       => 'ASC',
				),
				'suppress_filters' => false,
			)
		);
	}

	public static function shortcode_depoimentos() {
		$itens = self::itens( self::TIPO_DEPOIMENTO, 6 );
		if ( ! $itens ) {
			return '<span class="ga-vazio"></span>';
		}
		$html = '<div class="ga-grade-depoimentos">';
		foreach ( $itens as $p ) {
			$texto = get_post_meta( $p->ID, '_ga_texto', true );
			if ( '' === trim( (string) $texto ) ) {
				continue;
			}
			$nota    = max( 1, min( 5, (int) get_post_meta( $p->ID, '_ga_nota', true ) ) );
			$detalhe = get_post_meta( $p->ID, '_ga_detalhe', true );
			$html   .= '<figure class="ga-cartao ga-depoimento">'
				. '<p class="ga-estrelas-nota" role="img" aria-label="Nota ' . esc_attr( $nota ) . ' de 5">' . esc_html( str_repeat( '★', $nota ) ) . '</p>'
				. '<blockquote class="ga-depoimento-texto">“' . esc_html( $texto ) . '”</blockquote>'
				. '<figcaption class="ga-depoimento-nome"><strong>' . esc_html( $p->post_title ) . '</strong>'
				. ( $detalhe ? '<br>' . esc_html( $detalhe ) : '' ) . '</figcaption>'
				. '</figure>';
		}
		return $html . '</div>';
	}

	public static function shortcode_midia() {
		$itens = array();
		foreach ( self::itens( self::TIPO_MIDIA, 12 ) as $p ) {
			if ( has_post_thumbnail( $p->ID ) ) {
				$itens[] = $p;
			}
		}
		if ( ! $itens ) {
			return '<span class="ga-vazio"></span>';
		}
		$html = '<div class="ga-grade-midia">';
		foreach ( $itens as $p ) {
			$img  = get_the_post_thumbnail( $p->ID, 'medium', array( 'alt' => $p->post_title, 'loading' => 'lazy' ) );
			$link = get_post_meta( $p->ID, '_ga_link', true );
			if ( $link ) {
				$img = '<a href="' . esc_url( $link ) . '" target="_blank" rel="noopener nofollow">' . $img . '</a>';
			}
			$html .= '<div class="ga-logo-midia">' . $img . '</div>';
		}
		return $html . '</div>';
	}
}
