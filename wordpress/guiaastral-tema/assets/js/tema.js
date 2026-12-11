/* GuiaAstral: movimento das camadas do topo conforme o mouse (efeito parallax). */
( function () {
	// O topo fica parado quando o fim dele chega ao pé da tela; o resto da página passa por cima.
	function ajustarTopo() {
		document.querySelectorAll( '.ga-heroi' ).forEach( function ( secao ) {
			var topo = Math.min( 0, window.innerHeight - secao.offsetHeight );
			secao.style.setProperty( '--ga-heroi-topo', topo + 'px' );
		} );
	}
	ajustarTopo();
	window.addEventListener( 'resize', ajustarTopo );
	window.addEventListener( 'load', ajustarTopo );

	if ( window.matchMedia( '(prefers-reduced-motion: reduce)' ).matches ) {
		return;
	}
	document.querySelectorAll( '.ga-heroi' ).forEach( function ( secao ) {
		var camadas = secao.querySelectorAll( '.ga-camada[data-profundidade]' );
		if ( ! camadas.length ) {
			return;
		}
		var pendente = false;
		var mx = 0;
		var my = 0;
		function aplicar() {
			pendente = false;
			camadas.forEach( function ( c ) {
				var p = parseFloat( c.getAttribute( 'data-profundidade' ) ) || 0;
				c.style.transform = 'translate(' + ( mx * p ).toFixed( 1 ) + 'px, ' + ( my * p * 0.75 ).toFixed( 1 ) + 'px)';
			} );
		}
		secao.addEventListener( 'mousemove', function ( e ) {
			var r = secao.getBoundingClientRect();
			mx = ( e.clientX - r.left ) / r.width - 0.5;
			my = ( e.clientY - r.top ) / r.height - 0.5;
			if ( ! pendente ) {
				pendente = true;
				window.requestAnimationFrame( aplicar );
			}
		} );
		secao.addEventListener( 'mouseleave', function () {
			mx = 0;
			my = 0;
			window.requestAnimationFrame( aplicar );
		} );
	} );
} )();
