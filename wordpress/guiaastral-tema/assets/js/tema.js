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

/* Paginação dos artigos sem recarregar a página: troca só a lista, com transição suave. */
( function () {
	if ( ! window.fetch || ! window.DOMParser || ! window.history || ! history.pushState ) {
		return;
	}
	function listas( doc ) {
		return Array.prototype.slice.call( doc.querySelectorAll( '.wp-block-query.ga-blog:not(.ga-aleatorios)' ) );
	}
	var carregando = false;
	function trocar( url, indice, empurrar ) {
		var lista = listas( document )[ indice ];
		if ( ! lista || carregando ) {
			window.location.href = url;
			return;
		}
		carregando = true;
		lista.style.transition = 'opacity .25s ease';
		lista.style.opacity = '.35';
		lista.setAttribute( 'aria-busy', 'true' );
		fetch( url, { credentials: 'same-origin' } )
			.then( function ( r ) {
				if ( ! r.ok ) {
					throw new Error( 'erro' );
				}
				return r.text();
			} )
			.then( function ( texto ) {
				var nova = listas( new DOMParser().parseFromString( texto, 'text/html' ) )[ indice ];
				if ( ! nova ) {
					throw new Error( 'sem lista' );
				}
				lista.innerHTML = nova.innerHTML;
				lista.style.opacity = '1';
				lista.removeAttribute( 'aria-busy' );
				if ( empurrar ) {
					history.pushState( { gaLista: indice }, '', url );
				}
				var topo = lista.getBoundingClientRect().top + window.pageYOffset - 110;
				if ( topo < window.pageYOffset ) {
					window.scrollTo( { top: topo, behavior: 'smooth' } );
				}
				carregando = false;
			} )
			.catch( function () {
				window.location.href = url;
			} );
	}
	document.addEventListener( 'click', function ( e ) {
		if ( e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey ) {
			return;
		}
		var link = e.target.closest ? e.target.closest( '.ga-paginacao a' ) : null;
		var lista = link ? link.closest( '.wp-block-query.ga-blog' ) : null;
		if ( ! lista || link.origin !== window.location.origin ) {
			return;
		}
		e.preventDefault();
		trocar( link.href, listas( document ).indexOf( lista ), true );
	} );
	window.addEventListener( 'popstate', function () {
		if ( listas( document ).length ) {
			window.location.reload();
		}
	} );
} )();
