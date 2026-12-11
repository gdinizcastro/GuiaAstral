/* GuiaAstral: movimento das camadas do topo conforme o mouse (efeito parallax). */
( function () {
	// O topo só para quando o formulário inteiro (com o botão) já passou pela tela,
	// com uma folga embaixo. Aí o resto da página sobe por cima dele.
	var FOLGA = 140;
	var telaGrande = window.matchMedia( '(min-width: 782px)' );
	function ajustarTopo() {
		document.querySelectorAll( '.ga-heroi' ).forEach( function ( secao ) {
			if ( ! telaGrande.matches ) {
				secao.classList.remove( 'ga-fixo' );
				return;
			}
			var topo = Math.min( 0, window.innerHeight - FOLGA - secao.offsetHeight );
			secao.style.setProperty( '--ga-heroi-topo', topo + 'px' );
			secao.classList.add( 'ga-fixo' );
		} );
	}
	ajustarTopo();
	window.addEventListener( 'resize', ajustarTopo );
	window.addEventListener( 'load', ajustarTopo );
	if ( window.ResizeObserver ) {
		var observador = new ResizeObserver( ajustarTopo );
		document.querySelectorAll( '.ga-heroi' ).forEach( function ( s ) { observador.observe( s ); } );
	}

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
