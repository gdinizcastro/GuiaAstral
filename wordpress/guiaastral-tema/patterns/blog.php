<?php
/**
 * Title: Últimas publicações do blog
 * Slug: guiaastral/blog
 * Categories: guiaastral, posts
 * Description: Os 3 artigos mais recentes, com páginas que trocam sem recarregar o site.
 *
 * @package GuiaAstral
 */
?>
<!-- wp:group {"tagName":"section","metadata":{"name":"Últimas publicações"},"align":"full","anchor":"blog","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained"}} -->
<section id="blog" class="wp-block-group alignfull" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} -->
<div class="wp-block-group alignwide"><!-- wp:group {"layout":{"type":"default"}} -->
<div class="wp-block-group"><!-- wp:paragraph {"className":"ga-sobretitulo"} -->
<p class="ga-sobretitulo">Blog</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"style":{"spacing":{"margin":{"top":"8px"}}}} -->
<h2 class="wp-block-heading" style="margin-top:8px">Últimas publicações</h2>
<!-- /wp:heading --></div>
<!-- /wp:group -->

<!-- wp:paragraph {"className":"ga-link-forte"} -->
<p class="ga-link-forte"><a href="/blog/">Ver todos os artigos ›</a></p>
<!-- /wp:paragraph --></div>
<!-- /wp:group -->

<!-- wp:query {"queryId":21,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","author":"","search":"","exclude":[],"sticky":"","inherit":false},"enhancedPagination":true,"align":"wide","className":"ga-blog"} -->
<div class="wp-block-query alignwide ga-blog"><!-- wp:post-template {"style":{"spacing":{"blockGap":"22px"}},"layout":{"type":"grid","columnCount":3}} -->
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
<!-- /wp:query --></section>
<!-- /wp:group -->
