<?php
/**
 * Title: Rodapé
 * Slug: guiaastral/rodape
 * Categories: footer
 * Block Types: core/template-part/footer
 * Inserter: no
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"footer","align":"full","className":"ga-rodape","style":{"spacing":{"padding":{"top":"56px","bottom":"32px"}},"elements":{"link":{"color":{"text":"var:preset|color|dourado"},":hover":{"color":{"text":"var:preset|color|creme"}}}}},"backgroundColor":"noite","textColor":"creme","layout":{"type":"constrained"}} -->
<footer class="wp-block-group alignfull ga-rodape has-creme-color has-noite-background-color has-text-color has-background has-link-color" style="padding-top:56px;padding-bottom:32px"><!-- wp:columns {"align":"wide"} -->
<div class="wp-block-columns alignwide"><!-- wp:column {"width":"34%"} -->
<div class="wp-block-column" style="flex-basis:34%"><!-- wp:image {"width":"170px","linkDestination":"custom"} -->
<figure class="wp-block-image is-resized"><a href="/"><img src="<?php echo guiaastral_img( 'logo.png' ); ?>" alt="GuiaAstral" style="width:170px"/></a></figure>
<!-- /wp:image -->

<!-- wp:paragraph {"fontSize":"pequeno"} -->
<p class="has-pequeno-font-size">Astrologia explicada de um jeito simples, para quem está começando.</p>
<!-- /wp:paragraph -->

<!-- wp:social-links {"iconColor":"dourado","iconColorValue":"#DFB365","className":"is-style-logos-only ga-redes ga-redes-rodape","layout":{"type":"flex","flexWrap":"wrap"}} -->
<ul class="wp-block-social-links has-icon-color is-style-logos-only ga-redes ga-redes-rodape"><!-- wp:social-link {"url":"https://instagram.com/","service":"instagram"} /-->

<!-- wp:social-link {"url":"https://www.tiktok.com/","service":"tiktok"} /-->

<!-- wp:social-link {"url":"https://www.youtube.com/","service":"youtube"} /-->

<!-- wp:social-link {"url":"https://www.facebook.com/","service":"facebook"} /-->

<!-- wp:social-link {"url":"https://wa.me/","service":"whatsapp"} /--></ul>
<!-- /wp:social-links --></div>
<!-- /wp:column -->

<!-- wp:column -->
<div class="wp-block-column"><!-- wp:heading {"level":3,"fontSize":"normal","fontFamily":"texto"} -->
<h3 class="wp-block-heading has-texto-font-family has-normal-font-size">Soluções</h3>
<!-- /wp:heading -->

<!-- wp:list {"className":"ga-lista-limpa","fontSize":"pequeno"} -->
<ul class="wp-block-list ga-lista-limpa has-pequeno-font-size"><!-- wp:list-item -->
<li><a href="/produto/mapa-astral-completo/">Mapa Astral Completo</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/#mapa-gratis">Mapa Astral Grátis</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/horoscopo/">Horóscopo do Dia</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/sinastria-amorosa/">Sinastria Amorosa</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/revolucao-solar/">Revolução Solar</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/previsoes-do-ano/">Previsões do Ano</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/mapa-do-dinheiro/">Mapa do Dinheiro</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/mapa-da-sexualidade/">Mapa da Sexualidade</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/produto/tiragem-de-tarot/">Tiragem de Tarot</a></li>
<!-- /wp:list-item --></ul>
<!-- /wp:list --></div>
<!-- /wp:column -->

<!-- wp:column -->
<div class="wp-block-column"><!-- wp:heading {"level":3,"fontSize":"normal","fontFamily":"texto"} -->
<h3 class="wp-block-heading has-texto-font-family has-normal-font-size">Conteúdo</h3>
<!-- /wp:heading -->

<!-- wp:list {"className":"ga-lista-limpa","fontSize":"pequeno"} -->
<ul class="wp-block-list ga-lista-limpa has-pequeno-font-size"><!-- wp:list-item -->
<li><a href="/blog/">Blog</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/sobre/">Sobre o GuiaAstral</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/contato/">Contato</a></li>
<!-- /wp:list-item --></ul>
<!-- /wp:list --></div>
<!-- /wp:column -->

<!-- wp:column -->
<div class="wp-block-column"><!-- wp:heading {"level":3,"fontSize":"normal","fontFamily":"texto"} -->
<h3 class="wp-block-heading has-texto-font-family has-normal-font-size">Ajuda</h3>
<!-- /wp:heading -->

<!-- wp:list {"className":"ga-lista-limpa","fontSize":"pequeno"} -->
<ul class="wp-block-list ga-lista-limpa has-pequeno-font-size"><!-- wp:list-item -->
<li><a href="mailto:contato@guiaastral.shop">contato@guiaastral.shop</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/politica-de-privacidade/">Política de Privacidade</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li><a href="/termos-de-uso/">Termos de Uso</a></li>
<!-- /wp:list-item -->

<!-- wp:list-item -->
<li>Pagamento seguro: Pix e cartão pelo Mercado Pago</li>
<!-- /wp:list-item --></ul>
<!-- /wp:list --></div>
<!-- /wp:column --></div>
<!-- /wp:columns -->

<!-- wp:separator {"align":"wide","className":"ga-separador","style":{"spacing":{"margin":{"top":"32px","bottom":"16px"}}}} -->
<hr class="wp-block-separator alignwide has-alpha-channel-opacity ga-separador" style="margin-top:32px;margin-bottom:16px"/>
<!-- /wp:separator -->

<!-- wp:paragraph {"className":"ga-copyright","fontSize":"pequeno"} -->
<p class="ga-copyright has-pequeno-font-size">© <?php echo esc_html( wp_date( 'Y' ) ); ?> GuiaAstral · guiaastral.shop</p>
<!-- /wp:paragraph --></footer>
<!-- /wp:group -->
