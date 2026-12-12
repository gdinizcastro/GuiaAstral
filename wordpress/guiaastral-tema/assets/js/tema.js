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


/* GuiaAstral: carrossel automático dos produtos da home (avança um, pausa, avança outro). */
( function () {
	var PAUSA = 4500;
	var grade = document.querySelector( '#solucoes .ga-grade-produtos' );
	if ( ! grade || grade.children.length < 2 ) {
		return;
	}
	var caixa = document.createElement( 'div' );
	caixa.className = 'alignwide ga-carrossel-caixa';
	caixa.style.marginTop = grade.style.marginTop || '40px';
	grade.style.marginTop = '0';
	grade.classList.remove( 'alignwide' );
	grade.parentNode.insertBefore( caixa, grade );
	caixa.appendChild( grade );
	grade.classList.add( 'ga-carrossel' );

	function botao( classe, texto, rotulo ) {
		var b = document.createElement( 'button' );
		b.type = 'button';
		b.className = classe;
		b.textContent = texto;
		b.setAttribute( 'aria-label', rotulo );
		return b;
	}
	var ant = botao( 'ga-seta ga-seta-ant', '‹', 'Produto anterior' );
	var prox = botao( 'ga-seta ga-seta-prox', '›', 'Próximo produto' );
	var pontos = document.createElement( 'div' );
	pontos.className = 'ga-pontos';
	caixa.appendChild( ant );
	caixa.appendChild( prox );
	caixa.appendChild( pontos );

	function passo() {
		var c = grade.children;
		return c[ 1 ].offsetLeft - c[ 0 ].offsetLeft;
	}
	function total() {
		var visiveis = Math.max( 1, Math.round( grade.clientWidth / passo() ) );
		return Math.max( 1, grade.children.length - visiveis + 1 );
	}
	function atual() {
		return Math.round( grade.scrollLeft / passo() );
	}
	function ir( i ) {
		var n = total();
		i = ( i + n ) % n;
		grade.scrollTo( { left: i * passo(), behavior: 'smooth' } );
	}
	function desenharPontos() {
		var n = total();
		if ( pontos.children.length !== n ) {
			pontos.innerHTML = '';
			for ( var k = 0; k < n; k++ ) {
				( function ( idx ) {
					var p = botao( 'ga-ponto', '', 'Ir para o produto ' + ( idx + 1 ) );
					p.addEventListener( 'click', function () { ir( idx ); reiniciar(); } );
					pontos.appendChild( p );
				} )( k );
			}
		}
		var a = Math.min( atual(), n - 1 );
		Array.prototype.forEach.call( pontos.children, function ( p, idx ) {
			p.classList.toggle( 'ativo', idx === a );
		} );
	}
	var tempo = null;
	var pausado = false;
	function iniciar() {
		parar();
		if ( window.matchMedia( '(prefers-reduced-motion: reduce)' ).matches ) {
			return;
		}
		tempo = window.setInterval( function () {
			if ( ! pausado && ! document.hidden ) {
				ir( atual() + 1 );
			}
		}, PAUSA );
	}
	function parar() {
		if ( tempo ) {
			window.clearInterval( tempo );
			tempo = null;
		}
	}
	function reiniciar() { iniciar(); }
	ant.addEventListener( 'click', function () { ir( atual() - 1 ); reiniciar(); } );
	prox.addEventListener( 'click', function () { ir( atual() + 1 ); reiniciar(); } );
	caixa.addEventListener( 'mouseenter', function () { pausado = true; } );
	caixa.addEventListener( 'mouseleave', function () { pausado = false; } );
	caixa.addEventListener( 'focusin', function () { pausado = true; } );
	caixa.addEventListener( 'focusout', function () { pausado = false; } );
	// Toque: pausa enquanto o dedo está na tela e por um tempo depois.
	caixa.addEventListener( 'touchstart', function () { pausado = true; }, { passive: true } );
	caixa.addEventListener( 'touchend', function () { window.setTimeout( function () { pausado = false; }, PAUSA ); }, { passive: true } );
	grade.addEventListener( 'scroll', function () { window.requestAnimationFrame( desenharPontos ); }, { passive: true } );
	window.addEventListener( 'resize', desenharPontos );
	window.addEventListener( 'load', desenharPontos );
	desenharPontos();
	iniciar();
} )();
