<?php
/**
 * Title: Lista do blog com barra lateral
 * Slug: guiaastral/blog-lista
 * Categories: guiaastral
 * Inserter: no
 * Description: Página Blog: todos os artigos (paginação sem recarregar) e a barra lateral.
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"main","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:heading {"level":1,"fontSize":"titulo","align":"wide"} -->
<h1 class="wp-block-heading alignwide has-titulo-font-size">Blog</h1>
<!-- /wp:heading -->

<!-- wp:columns {"align":"wide","className":"ga-blog-colunas","style":{"spacing":{"blockGap":{"left":"40px"}}}} -->
<div class="wp-block-columns alignwide ga-blog-colunas"><!-- wp:column {"width":"68%"} -->
<div class="wp-block-column" style="flex-basis:68%"><!-- wp:query {"queryId":31,"query":{"perPage":6,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","author":"","search":"","exclude":[],"sticky":"","inherit":false},"className":"ga-blog"} -->
<div class="wp-block-query ga-blog"><!-- wp:post-template {"style":{"spacing":{"blockGap":"22px"}},"layout":{"type":"grid","columnCount":2}} -->
<!-- wp:group {"className":"ga-cartao ga-post","layout":{"type":"default"}} -->
<div class="wp-block-group ga-cartao ga-post"><!-- wp:post-featured-image {"isLink":true,"aspectRatio":"16/10"} /-->

<!-- wp:group {"className":"ga-post-corpo","layout":{"type":"default"}} -->
<div class="wp-block-group ga-post-corpo"><!-- wp:group {"className":"ga-post-meta","layout":{"type":"flex","flexWrap":"wrap"}} -->
<div class="wp-block-group ga-post-meta"><!-- wp:post-terms {"term":"category"} /-->

<!-- wp:post-date /--></div>
<!-- /wp:group -->

<!-- wp:post-title {"level":3,"isLink":true} /-->

<!-- wp:post-excerpt {"moreText":"Ler artigo ›","excerptLength":22} /--></div>
<!-- /wp:group --></div>
<!-- /wp:group -->
<!-- /wp:post-template -->

<!-- wp:query-pagination {"paginationArrow":"chevron","className":"ga-paginacao","layout":{"type":"flex","justifyContent":"center"}} -->
<!-- wp:query-pagination-previous {"label":"Anteriores"} /-->

<!-- wp:query-pagination-numbers /-->

<!-- wp:query-pagination-next {"label":"Próximos"} /-->
<!-- /wp:query-pagination -->

<!-- wp:query-no-results -->
<!-- wp:paragraph {"align":"center"} -->
<p class="has-text-align-center">Em breve, os primeiros artigos do blog.</p>
<!-- /wp:paragraph -->
<!-- /wp:query-no-results --></div>
<!-- /wp:query --></div>
<!-- /wp:column -->

<!-- wp:column {"width":"32%"} -->
<div class="wp-block-column" style="flex-basis:32%"><!-- wp:pattern {"slug":"guiaastral/sidebar-blog"} /--></div>
<!-- /wp:column --></div>
<!-- /wp:columns --></main>
<!-- /wp:group -->
