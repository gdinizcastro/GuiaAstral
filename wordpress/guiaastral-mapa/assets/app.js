/* GuiaAstral: app (PWA/TWA), modo app e notificações push. */
(function () {
  'use strict';
  var cfg = window.GuiaAstralApp || {};
  var html = document.documentElement;
  var noApp = html.classList.contains('ga-app');
  var CHAVE_SIGNO = 'ga_signo';

  function $(sel, raiz) { return (raiz || document).querySelector(sel); }
  function $$(sel, raiz) { return Array.prototype.slice.call((raiz || document).querySelectorAll(sel)); }
  function guardar(k, v) { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) {} }
  function ler(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  // ------------------------------------------------------------ service worker

  var registro = null;
  function registrarSW() {
    if (!('serviceWorker' in navigator) || !cfg.sw) return Promise.resolve(null);
    if (!registro) {
      registro = navigator.serviceWorker.register(cfg.sw, { scope: '/' })
        .then(function () { return navigator.serviceWorker.ready; })
        .catch(function () { return null; });
    }
    return registro;
  }
  if (!cfg.admin) {
    if (document.readyState === 'complete') registrarSW();
    else window.addEventListener('load', registrarSW);
  }

  // ------------------------------------------------------------ modo app (só dentro do app Android)

  function caminho() { return location.pathname.replace(/\/+$/, '/') ; }
  function ehProduto18(href) { return /\/produto\/[^\/]*sexualidade/.test(href || ''); }

  function mostrarAvisoLoja() {
    var a = $('.ga-app-aviso-loja');
    if (a) { a.hidden = false; var b = $('.ga-app-aviso-fechar', a); if (b) b.focus(); }
  }

  function limparPagina() {
    if (!noApp) return;
    if (cfg.sem18) {
      $$('a[href*="/produto/"]').forEach(function (a) {
        if (!ehProduto18(a.getAttribute('href'))) return;
        var caixa = a.closest('.ga-produto, .ga-prod-mini, .wp-block-navigation-item, li, .ga-combo-card, article, .ga-app-produto') || a;
        if (caixa.style.display !== 'none') caixa.style.display = 'none';
      });
    }
    if (cfg.loja === 'vitrine') {
      $$('.ga-produto .wp-block-button__link, .ga-oferta-botao').forEach(function (b) {
        if (b.dataset.gaVitrine) return;
        b.dataset.gaVitrine = '1';
        b.textContent = b.classList.contains('ga-oferta-botao') ? 'Conhecer o mapa completo' : 'Saiba mais';
      });
      $$('.ga-prod-mini-texto > span').forEach(function (sp) { if (sp.textContent !== 'PDF por e-mail') sp.textContent = 'PDF por e-mail'; });
      $$('.wp-block-navigation-item__description').forEach(function (d) {
        var novo = d.textContent.replace(/\s*·?\s*R\$\s*[\d.,]+/g, '');
        if (novo !== d.textContent) d.textContent = novo;
      });
      var form = $('form.cart, .wc-block-add-to-cart-form, .wp-block-add-to-cart-form');
      if (form && !$('.ga-app-disponivel')) {
        var p = document.createElement('p');
        p.className = 'ga-app-disponivel';
        p.innerHTML = '<strong>Disponível no site guiaastral.shop</strong><br>As leituras completas são vendidas no nosso site.';
        form.parentNode.insertBefore(p, form);
      }
    }
  }

  if (noApp) {
    var c = caminho();
    if (cfg.sem18 && ehProduto18(c)) { location.replace(cfg.app); return; }
    if (cfg.loja === 'esconder' && /\/produto\//.test(c)) { location.replace(cfg.app); return; }
    if (cfg.loja !== 'completa' && (c.indexOf(cfg.carrinho) === 0 || c.indexOf(cfg.checkout) === 0)) {
      location.replace(cfg.app + '#produtos');
      return;
    }

    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a, button');
      if (!a) return;
      if (a.classList.contains('ga-app-aviso-fechar')) { a.closest('.ga-app-aviso-loja').hidden = true; return; }
      if (cfg.loja === 'completa') return;
      var href = a.getAttribute('href') || '';
      var compra = a.matches('.add_to_cart_button, .single_add_to_cart_button, .ajax_add_to_cart, .ga-carrinho, .ga-carrinho *') ||
        /[?&]add-to-cart=/.test(href) ||
        (href && (href.indexOf(cfg.carrinho) !== -1 || href.indexOf(cfg.checkout) !== -1));
      if (compra) { e.preventDefault(); e.stopPropagation(); mostrarAvisoLoja(); }
    }, true);

    document.addEventListener('submit', function (e) {
      if (cfg.loja !== 'completa' && e.target.matches && e.target.matches('form.cart')) {
        e.preventDefault(); mostrarAvisoLoja();
      }
    }, true);

    document.addEventListener('DOMContentLoaded', limparPagina);
    if (document.readyState !== 'loading') limparPagina();
    var espera = null;
    new MutationObserver(function () {
      clearTimeout(espera); espera = setTimeout(limparPagina, 150);
    }).observe(document.documentElement, { childList: true, subtree: true });
  } else if (cfg.linkPlay) {
    // No site: troca o "Em breve" da faixa do topo pelo link da Play Store.
    document.addEventListener('DOMContentLoaded', function () {
      var t = $('.ga-faixa-app-texto');
      if (!t) return;
      t.innerHTML = '';
      var forte = document.createElement('strong');
      forte.textContent = 'Baixe o app GuiaAstral: seu horóscopo no celular, todo dia. ';
      var link = document.createElement('a');
      link.href = cfg.linkPlay; link.target = '_blank'; link.rel = 'noopener';
      link.textContent = 'Baixar no Google Play';
      t.appendChild(forte); t.appendChild(link);
    });
  }

  // ------------------------------------------------------------ tela inicial (/app/)

  function signoAtual() {
    var m = /[?&]signo=([a-z]+)/.exec(location.search);
    if (m && cfg.signos && cfg.signos[m[1]]) guardar(CHAVE_SIGNO, m[1]);
    var s = ler(CHAVE_SIGNO);
    return s && cfg.signos && cfg.signos[s] ? s : null;
  }

  function mostrarSigno(raiz) {
    var s = signoAtual();
    var escolha = $('[data-ga-escolha]', raiz);
    $$('.ga-app-signo', raiz).forEach(function (art) { art.hidden = art.dataset.signo !== s; });
    if (escolha) escolha.hidden = !!s && !!$('.ga-app-signo[data-signo="' + s + '"]', raiz);
  }

  function iniciarTela() {
    var raiz = $('.ga-app-inicio');
    if (!raiz) return;
    mostrarSigno(raiz);
    raiz.addEventListener('click', function (e) {
      var b = e.target.closest('[data-signo].ga-app-botao-signo');
      if (b) {
        guardar(CHAVE_SIGNO, b.dataset.signo);
        mostrarSigno(raiz);
        atualizarCartao();
        sincronizarSigno();
        var art = $('.ga-app-signo[data-signo="' + b.dataset.signo + '"]', raiz);
        if (art) art.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }
      if (e.target.closest('[data-ga-trocar]')) {
        guardar(CHAVE_SIGNO, null);
        $$('.ga-app-signo', raiz).forEach(function (art) { art.hidden = true; });
        var esc = $('[data-ga-escolha]', raiz);
        if (esc) { esc.hidden = false; esc.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      }
    });
  }

  // ------------------------------------------------------------ notificações

  function suportaPush() {
    return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window && !!cfg.chave;
  }

  function chaveEmBytes(b64) {
    var pad = '='.repeat((4 - (b64.length % 4)) % 4);
    var bruto = atob((b64 + pad).replace(/-/g, '+').replace(/_/g, '/'));
    var saida = new Uint8Array(bruto.length);
    for (var i = 0; i < bruto.length; i++) saida[i] = bruto.charCodeAt(i);
    return saida;
  }

  function assinaturaAtual() {
    return registrarSW().then(function (reg) { return reg ? reg.pushManager.getSubscription() : null; });
  }

  function enviar(url, dados) {
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify(dados)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (!r.ok) throw new Error(j.mensagem || 'Não foi possível concluir agora.');
        return j;
      });
    });
  }

  function dadosAssinatura(s, extra) {
    var j = s.toJSON();
    var d = { endpoint: j.endpoint, p256dh: j.keys.p256dh, auth: j.keys.auth, signo: signoAtual(), origem: noApp ? 'app' : 'site' };
    for (var k in extra || {}) d[k] = extra[k];
    return d;
  }

  function assinar(extra) {
    if (!suportaPush()) return Promise.reject(new Error('Este navegador não aceita notificações.'));
    return Notification.requestPermission().then(function (perm) {
      if (perm !== 'granted') throw new Error('As notificações estão bloqueadas. Libere nas configurações do aparelho (Apps > GuiaAstral > Notificações) e tente de novo.');
      return registrarSW();
    }).then(function (reg) {
      if (!reg) throw new Error('Não foi possível preparar as notificações neste navegador.');
      return reg.pushManager.getSubscription().then(function (s) {
        return s || reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: chaveEmBytes(cfg.chave) });
      }).catch(function () {
        throw new Error('Não foi possível ativar as notificações neste aparelho. Confira se o Chrome está atualizado e tente de novo.');
      });
    }).then(function (s) {
      return enviar(cfg.inscrever, dadosAssinatura(s, extra)).then(function () { return s; });
    });
  }

  function sincronizarSigno() {
    if (!suportaPush() || Notification.permission !== 'granted') return;
    assinaturaAtual().then(function (s) {
      if (s) enviar(cfg.inscrever, dadosAssinatura(s, { boas_vindas: false })).catch(function () {});
    });
  }

  function atualizarCartao() {
    var cartao = $('[data-ga-notif]');
    if (!cartao) return;
    if (!suportaPush()) { cartao.hidden = true; return; }
    cartao.hidden = false;
    var titulo = $('[data-ga-notif-titulo]', cartao);
    var texto = $('[data-ga-notif-texto]', cartao);
    var ativar = $('[data-ga-notif-ativar]', cartao);
    var desligar = $('[data-ga-notif-desligar]', cartao);
    var s = signoAtual();
    var nome = s ? cfg.signos[s] : '';
    assinaturaAtual().then(function (sub) {
      var ligado = !!sub && Notification.permission === 'granted';
      cartao.classList.toggle('ga-ligado', ligado);
      ativar.hidden = ligado;
      desligar.hidden = !ligado;
      if (ligado) {
        titulo.textContent = 'Notificações ativadas ✓';
        texto.textContent = nome
          ? 'Todo dia às ' + cfg.horaPush + 'h chega o horóscopo de ' + nome + '. Trocou de signo aqui em cima? A gente atualiza sozinho.'
          : 'Todo dia às ' + cfg.horaPush + 'h chegam as energias do dia. Escolha o seu signo aqui em cima para receber o seu horóscopo.';
      } else {
        titulo.textContent = nome ? 'O horóscopo de ' + nome + ' todo dia às ' + cfg.horaPush + 'h' : 'Seu horóscopo todo dia às ' + cfg.horaPush + 'h';
        texto.textContent = 'Ative as notificações e receba o horóscopo do seu signo toda manhã, além de avisos de Lua cheia e datas especiais.';
      }
    });
  }

  function iniciarCartao() {
    var cartao = $('[data-ga-notif]');
    if (!cartao) return;
    var erro = $('[data-ga-notif-erro]', cartao);
    function falhou(e) { erro.textContent = e.message; erro.hidden = false; }
    $('[data-ga-notif-ativar]', cartao).addEventListener('click', function (ev) {
      var b = ev.currentTarget; b.disabled = true; erro.hidden = true;
      assinar().then(atualizarCartao).catch(falhou).then(function () { b.disabled = false; });
    });
    $('[data-ga-notif-desligar]', cartao).addEventListener('click', function (ev) {
      var b = ev.currentTarget; b.disabled = true; erro.hidden = true;
      assinaturaAtual().then(function (s) {
        if (!s) return;
        var endpoint = s.endpoint;
        return s.unsubscribe().then(function () { return enviar(cfg.cancelar, { endpoint: endpoint }); });
      }).then(atualizarCartao).catch(falhou).then(function () { b.disabled = false; });
    });
    atualizarCartao();
  }

  // ------------------------------------------------------------ painel (testar neste navegador)

  function iniciarAdmin() {
    var botao = $('#ga-aviso-teste');
    if (!botao) return;
    var msg = $('#ga-aviso-teste-msg');
    botao.addEventListener('click', function () {
      var form = $('#ga-form-aviso');
      if (!form.reportValidity()) return;
      botao.disabled = true;
      msg.textContent = 'Preparando este navegador…';
      assinar({ diario: false, boas_vindas: false, origem: 'site', signo: null }).then(function (s) {
        $('#ga-aviso-apenas').value = s.endpoint;
        form.submit();
      }).catch(function (e) {
        msg.textContent = e.message;
        botao.disabled = false;
      });
    });
  }

  function iniciar() {
    iniciarTela();
    iniciarCartao();
    if (cfg.admin) iniciarAdmin();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
