/* GuiaAstral: movimento das camadas do topo conforme o mouse (efeito parallax). */
( function () {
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
