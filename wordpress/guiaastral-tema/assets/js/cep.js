/* GuiaAstral: preenche rua, cidade e estado ao digitar o CEP no checkout (ViaCEP). */
( function () {
	var CAMPOS = {
		cep: '#billing-postcode, #shipping-postcode, #billing_postcode, #shipping_postcode',
		rua: [ '#billing-address_1', '#shipping-address_1', '#billing_address_1', '#shipping_address_1' ],
		bairro: [ '#billing-address_2', '#shipping-address_2', '#billing_address_2', '#shipping_address_2' ],
		cidade: [ '#billing-city', '#shipping-city', '#billing_city', '#shipping_city' ],
		estado: [ '#billing-state', '#shipping-state', '#billing_state', '#shipping_state' ]
	};

	// Define o valor de um campo do React/Woo e avisa a página.
	function definir( el, valor ) {
		if ( ! el || valor === undefined || valor === null ) {
			return;
		}
		var proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
		var setter = Object.getOwnPropertyDescriptor( proto, 'value' ).set;
		setter.call( el, valor );
		el.dispatchEvent( new Event( 'input', { bubbles: true } ) );
		el.dispatchEvent( new Event( 'change', { bubbles: true } ) );
		if ( window.jQuery ) {
			window.jQuery( el ).trigger( 'change' );
		}
	}
	function achar( lista, ref ) {
		// Prefere o campo do mesmo bloco (cobrança ou entrega) do CEP digitado.
		var prefixo = /shipping/.test( ref.id ) ? 'shipping' : 'billing';
		for ( var i = 0; i < lista.length; i++ ) {
			if ( lista[ i ].indexOf( prefixo ) === 1 && document.querySelector( lista[ i ] ) ) {
				return document.querySelector( lista[ i ] );
			}
		}
		return null;
	}
	var ultimo = '';
	function buscar( campo ) {
		var cep = campo.value.replace( /\D/g, '' );
		if ( cep.length !== 8 || cep === ultimo ) {
			return;
		}
		ultimo = cep;
		fetch( 'https://viacep.com.br/ws/' + cep + '/json/' )
			.then( function ( r ) { return r.json(); } )
			.then( function ( d ) {
				if ( ! d || d.erro ) {
					return;
				}
				var rua = achar( CAMPOS.rua, campo );
				var cidade = achar( CAMPOS.cidade, campo );
				var estado = achar( CAMPOS.estado, campo );
				var bairro = achar( CAMPOS.bairro, campo );
				if ( estado ) { definir( estado, d.uf ); }
				// Pequena espera: trocar o estado faz o Woo redesenhar o formulário.
				window.setTimeout( function () {
					rua = achar( CAMPOS.rua, campo ) || rua;
					cidade = achar( CAMPOS.cidade, campo ) || cidade;
					if ( rua && d.logradouro ) { definir( rua, d.logradouro ); }
					if ( cidade && d.localidade ) { definir( cidade, d.localidade ); }
					if ( bairro && d.bairro && ! bairro.value ) { definir( bairro, d.bairro ); }
					if ( rua ) { rua.focus(); }
				}, 300 );
			} )
			.catch( function () { /* sem internet ou ViaCEP fora do ar: o cliente preenche à mão */ } );
	}
	document.addEventListener( 'input', function ( e ) {
		if ( e.target && e.target.matches && e.target.matches( CAMPOS.cep ) ) {
			buscar( e.target );
		}
	} );
	document.addEventListener( 'focusout', function ( e ) {
		if ( e.target && e.target.matches && e.target.matches( CAMPOS.cep ) ) {
			ultimo = '';
			buscar( e.target );
		}
	} );
} )();
