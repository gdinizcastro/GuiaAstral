<?php
/**
 * Title: Dúvidas frequentes
 * Slug: guiaastral/duvidas
 * Categories: guiaastral
 * Description: Perguntas e respostas que abrem e fecham.
 *
 * @package GuiaAstral
 */
$duvidas = array(
	array( 'Preciso saber a hora em que nasci?', 'Ajuda bastante, porque é a hora que mostra o Ascendente e as casas. Sem ela, você recebe o mapa com tudo o que dá para calcular pela data e pela cidade.' ),
	array( 'Em quanto tempo recebo o PDF?', 'Em poucos minutos depois que o pagamento é confirmado. Se não aparecer, olhe também a caixa de spam.' ),
	array( 'Posso dar o mapa de presente?', 'Pode. Basta preencher os dados de nascimento da pessoa, com a autorização dela.' ),
	array( 'Qual a diferença entre o grátis e o completo?', 'O grátis mostra seu Sol, sua Lua e seu Ascendente. O completo é um PDF com todos os planetas, casas e aspectos explicados.' ),
);
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Dúvidas frequentes"},"align":"full","anchor":"duvidas","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained","contentSize":"860px"}} -->
<section id="duvidas" class="wp-block-group alignfull" style="padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:heading {"textAlign":"center"} -->
<h2 class="wp-block-heading has-text-align-center">Dúvidas frequentes</h2>
<!-- /wp:heading -->
<?php foreach ( $duvidas as $d ) : ?>
<!-- wp:details {"className":"ga-duvida"} -->
<details class="wp-block-details ga-duvida"><summary><?php echo esc_html( $d[0] ); ?></summary><!-- wp:paragraph -->
<p><?php echo esc_html( $d[1] ); ?></p>
<!-- /wp:paragraph --></details>
<!-- /wp:details -->
<?php endforeach; ?></section>
<!-- /wp:group -->
