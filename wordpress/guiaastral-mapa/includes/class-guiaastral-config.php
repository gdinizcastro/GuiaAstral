<?php
/**
 * Página de configurações: WooCommerce > GuiaAstral.
 */

defined( 'ABSPATH' ) || exit;

class GuiaAstral_Config {

	const OPCAO = 'guiaastral_config';

	public static function iniciar() {
		add_action( 'admin_menu', array( __CLASS__, 'menu' ), 60 );
		add_action( 'admin_init', array( __CLASS__, 'registrar' ) );
	}

	/** URL do serviço, sem barra no fim. Ex.: https://servico.guiaastral.shop */
	public static function url_servico() {
		$opcoes = get_option( self::OPCAO, array() );
		return untrailingslashit( (string) ( $opcoes['url_servico'] ?? '' ) );
	}

	/**
	 * Segredo compartilhado com o serviço. Pode vir de uma constante no wp-config.php
	 * (define( 'GUIAASTRAL_SEGREDO', '...' );), que tem prioridade sobre a tela de configuração.
	 */
	public static function segredo() {
		if ( defined( 'GUIAASTRAL_SEGREDO' ) && GUIAASTRAL_SEGREDO ) {
			return (string) GUIAASTRAL_SEGREDO;
		}
		$opcoes = get_option( self::OPCAO, array() );
		return (string) ( $opcoes['segredo'] ?? '' );
	}

	/** IDs dos produtos marcados como mapa astral na página de configurações. */
	public static function produtos() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos'] ?? array() ) );
	}

	/** IDs dos produtos marcados como sinastria (dados de duas pessoas). */
	public static function produtos_sinastria() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_sinastria'] ?? array() ) );
	}

	/** IDs dos produtos marcados como revolução solar (pedem a cidade do aniversário). */
	public static function produtos_revolucao() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_revolucao'] ?? array() ) );
	}

	/** IDs dos produtos marcados como previsões do ano (pedem o ano). */
	public static function produtos_previsoes() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_previsoes'] ?? array() ) );
	}

	/** IDs dos produtos marcados como mapa do dinheiro (hora obrigatória). */
	public static function produtos_dinheiro() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_dinheiro'] ?? array() ) );
	}

	/** IDs dos produtos marcados como mapa da sexualidade (18+, hora obrigatória). */
	public static function produtos_sexualidade() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_sexualidade'] ?? array() ) );
	}

	/** IDs dos produtos marcados como tiragem de tarot (sem dados de nascimento). */
	public static function produtos_tarot() {
		$opcoes = get_option( self::OPCAO, array() );
		return array_map( 'absint', (array) ( $opcoes['produtos_tarot'] ?? array() ) );
	}

	public static function concluir_automaticamente() {
		$opcoes = get_option( self::OPCAO, array() );
		return ! isset( $opcoes['concluir'] ) || '1' === $opcoes['concluir'];
	}

	public static function menu() {
		add_submenu_page( 'woocommerce', 'GuiaAstral', 'GuiaAstral', 'manage_woocommerce', 'guiaastral', array( __CLASS__, 'pagina' ) );
	}

	public static function registrar() {
		register_setting(
			'guiaastral',
			self::OPCAO,
			array(
				'type'              => 'array',
				'sanitize_callback' => array( __CLASS__, 'limpar' ),
			)
		);
	}

	public static function limpar( $entrada ) {
		$atual = get_option( self::OPCAO, array() );
		$saida = array(
			'url_servico' => esc_url_raw( trim( (string) ( $entrada['url_servico'] ?? '' ) ) ),
			'concluir'    => empty( $entrada['concluir'] ) ? '0' : '1',
			'produtos'    => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos'] ?? array() ) ) ) ),
			'produtos_sinastria' => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_sinastria'] ?? array() ) ) ) ),
			'produtos_revolucao' => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_revolucao'] ?? array() ) ) ) ),
			'produtos_previsoes' => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_previsoes'] ?? array() ) ) ) ),
			'produtos_dinheiro'  => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_dinheiro'] ?? array() ) ) ) ),
			'produtos_tarot'     => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_tarot'] ?? array() ) ) ) ),
			'produtos_sexualidade' => array_values( array_filter( array_map( 'absint', (array) ( $entrada['produtos_sexualidade'] ?? array() ) ) ) ),
			// Campo de senha em branco = manter o segredo que já estava salvo.
			'segredo'     => '' === trim( (string) ( $entrada['segredo'] ?? '' ) )
				? (string) ( $atual['segredo'] ?? '' )
				: sanitize_text_field( trim( $entrada['segredo'] ) ),
		);
		return $saida;
	}

	public static function pagina() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			return;
		}
		$url        = self::url_servico();
		$tem_segredo = '' !== self::segredo();
		$constante  = defined( 'GUIAASTRAL_SEGREDO' ) && GUIAASTRAL_SEGREDO;
		$teste      = null;
		if ( isset( $_GET['testar'] ) && check_admin_referer( 'guiaastral_testar' ) ) {
			$teste = GuiaAstral_Cliente::testar_conexao();
		}
		?>
		<div class="wrap">
			<h1>GuiaAstral – Mapa Astral</h1>
			<?php if ( null !== $teste ) : ?>
				<div class="notice <?php echo $teste['ok'] ? 'notice-success' : 'notice-error'; ?>"><p><?php echo esc_html( $teste['mensagem'] ); ?></p></div>
			<?php endif; ?>
			<form method="post" action="options.php">
				<?php settings_fields( 'guiaastral' ); ?>
				<table class="form-table" role="presentation">
					<tr>
						<th scope="row"><label for="ga-url">Endereço do serviço</label></th>
						<td><input id="ga-url" class="regular-text" type="url" name="<?php echo esc_attr( self::OPCAO ); ?>[url_servico]" value="<?php echo esc_attr( $url ); ?>" placeholder="https://servico.guiaastral.shop">
						<p class="description">O endereço do VPS onde o serviço de mapas está instalado.</p></td>
					</tr>
					<tr>
						<th scope="row"><label for="ga-segredo">Segredo do webhook</label></th>
						<td>
							<?php if ( $constante ) : ?>
								<p>Definido no <code>wp-config.php</code> (constante <code>GUIAASTRAL_SEGREDO</code>).</p>
							<?php else : ?>
								<input id="ga-segredo" class="regular-text" type="password" autocomplete="new-password" name="<?php echo esc_attr( self::OPCAO ); ?>[segredo]" value="" placeholder="<?php echo $tem_segredo ? '•••••••• (salvo; deixe em branco para manter)' : ''; ?>">
								<p class="description">O mesmo valor de <code>SEGREDO_WEBHOOK</code> no arquivo <code>/etc/guiaastral/guiaastral.env</code> do servidor.</p>
							<?php endif; ?>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de mapa astral</th>
						<td>
							<?php
							$produtos = wc_get_products(
								array(
									'limit'   => 200,
									'status'  => array( 'publish', 'draft', 'private' ),
									'orderby' => 'title',
									'order'   => 'ASC',
								)
							);
							$marcados = self::produtos();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_PRODUTO ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados pedem os dados de nascimento e geram o PDF após o pagamento.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de sinastria</th>
						<td>
							<?php
							$marcados_sin = self::produtos_sinastria();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_sinastria][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_sin, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_SINASTRIA ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados aqui pedem os dados de <strong>duas pessoas</strong> e geram o PDF da sinastria. Não marque o mesmo produto nas duas listas.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de revolução solar</th>
						<td>
							<?php
							$marcados_rs = self::produtos_revolucao();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_revolucao][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_rs, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_REVOLUCAO ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados aqui pedem os dados de nascimento (com hora obrigatória), o ano e a cidade onde a pessoa vai estar no aniversário, e geram o PDF da Revolução Solar. Marque cada produto em uma lista só.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de previsões do ano</th>
						<td>
							<?php
							$marcados_pv = self::produtos_previsoes();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_previsoes][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_pv, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_PREVISOES ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados aqui pedem os dados de nascimento e o ano (janeiro a dezembro), e geram o PDF das Previsões do Ano com os trânsitos mês a mês. Marque cada produto em uma lista só.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de mapa do dinheiro</th>
						<td>
							<?php
							$marcados_md = self::produtos_dinheiro();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_dinheiro][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_md, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_DINHEIRO ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados aqui pedem os dados de nascimento (com hora obrigatória) e geram o PDF do Mapa do Dinheiro (casas 2, 6, 8 e 10, Vênus, Júpiter, Saturno e Parte da Fortuna). Marque cada produto em uma lista só.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de mapa da sexualidade</th>
						<td>
							<?php
							$marcados_sx = self::produtos_sexualidade();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_sexualidade][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_sx, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_SEXUALIDADE ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Conteúdo 18+. Os produtos marcados aqui mostram um aviso de conteúdo adulto, pedem os dados de nascimento (com hora obrigatória) e a confirmação de maioridade, e geram o PDF do Mapa da Sexualidade (Vênus, Marte, Lua, Plutão, Lua Negra e casas 5, 7, 8 e 12). Marque cada produto em uma lista só.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Produtos de tiragem de tarot</th>
						<td>
							<?php
							$marcados_tr = self::produtos_tarot();
							if ( ! $produtos ) {
								echo '<p>Nenhum produto criado ainda.</p>';
							}
							foreach ( $produtos as $p ) {
								printf(
									'<label style="display:block;margin-bottom:4px"><input type="checkbox" name="%s[produtos_tarot][]" value="%d" %s> %s</label>',
									esc_attr( self::OPCAO ),
									(int) $p->get_id(),
									checked( in_array( $p->get_id(), $marcados_tr, true ) || 'yes' === $p->get_meta( GuiaAstral_Formulario::META_TAROT ), true, false ),
									esc_html( $p->get_name() )
								);
							}
							?>
							<p class="description">Os produtos marcados aqui pedem só nome, tema e pergunta (sem dados de nascimento) e geram o PDF da Tiragem de Tarot de 5 cartas. Marque cada produto em uma lista só.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Concluir pedidos</th>
						<td><label><input type="checkbox" name="<?php echo esc_attr( self::OPCAO ); ?>[concluir]" value="1" <?php checked( self::concluir_automaticamente() ); ?>>
						Marcar o pedido como <em>Concluído</em> assim que o serviço aceitar gerar o mapa</label></td>
					</tr>
				</table>
				<?php submit_button( 'Salvar' ); ?>
			</form>
			<p><a class="button" href="<?php echo esc_url( wp_nonce_url( admin_url( 'admin.php?page=guiaastral&testar=1' ), 'guiaastral_testar' ) ); ?>">Testar conexão com o serviço</a></p>
			<h2>Como usar</h2>
			<ol>
				<li>Crie um produto <strong>virtual</strong> (ex.: “Mapa Astral Completo”, R$ 89,90).</li>
				<li>Marque o produto em <strong>Produtos de mapa astral</strong>, acima, e salve.</li>
				<li>A página do produto passa a pedir nome, data, hora e cidade de nascimento.</li>
				<li>Quando o pagamento é aprovado, o pedido vai para o serviço e o PDF chega por email.</li>
				<li>Para a sinastria, crie outro produto virtual (ex.: “Sinastria Amorosa”) e marque em <strong>Produtos de sinastria</strong>: a página pede os dados das duas pessoas.</li>
				<li>Para a Revolução Solar, crie outro produto virtual (ex.: “Revolução Solar”, R$ 79,90) e marque em <strong>Produtos de revolução solar</strong>.</li>
				<li>Se precisar, abra o pedido e use a ação <strong>Reenviar mapa astral</strong>.</li>
			</ol>
		</div>
		<?php
	}
}
