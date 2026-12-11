/* Mapa grátis: envia o formulário e mostra o resumo. Sem dependências.
   A busca de cidades e a opção "não sei a hora" vêm de formulario.js.
   Se existir a página de resultado ([guiaastral_mapa_gratis_resultado]), o resumo é
   guardado no navegador (sessionStorage) e o visitante vai para lá. */
(function () {
  'use strict';

  var CHAVE = 'guiaastral_mapa_gratis';
  var cfg = window.GuiaAstralGratis;
  if (!cfg) return;

  function el(tag, classe, texto) {
    var e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texto) e.textContent = texto;
    return e;
  }

  // ---------- Desenho do resultado ----------
  function desenhar(caixa, r, pagina) {
    caixa.innerHTML = '';
    var primeiroNome = (r.nome || '').split(' ')[0];

    var topo = el('div', 'ga-res-topo');
    topo.appendChild(el('p', 'ga-res-sobre', 'Seu mapa astral grátis'));
    topo.appendChild(el('h2', 'ga-res-titulo', primeiroNome ? primeiroNome + ', este é o seu céu' : 'Este é o seu céu'));
    topo.appendChild(el('p', 'ga-nascimento', r.nascimento));
    caixa.appendChild(topo);

    var corpo = el('div', 'ga-res-corpo');
    if (r.roda) {
      var figura = el('figure', 'ga-res-roda');
      var img = el('img', 'ga-roda');
      img.src = r.roda;
      img.alt = 'Roda do seu mapa astral';
      img.width = 600;
      img.height = 600;
      figura.appendChild(img);
      if (r.elemento_dominante) {
        figura.appendChild(el('figcaption', '',
          'Elemento que mais aparece no seu mapa: ' + r.elemento_dominante.nome +
          ' (' + r.elemento_dominante.porcentagem + '%)'));
      }
      corpo.appendChild(figura);
    }

    var textos = el('div', 'ga-res-textos');
    (r.itens || []).forEach(function (item) {
      var bloco = el('div', 'ga-item ga-res-item');
      var cab = el('div', 'ga-res-item-cab');
      if (item.simbolo) cab.appendChild(el('span', 'ga-res-simbolo', item.simbolo));
      var tit = el('div');
      tit.appendChild(el('h3', '', item.titulo));
      tit.appendChild(el('p', 'ga-sub', item.subtitulo));
      cab.appendChild(tit);
      bloco.appendChild(cab);
      if (item.texto) bloco.appendChild(el('p', 'ga-res-texto', item.texto));
      textos.appendChild(bloco);
    });
    (r.avisos || []).forEach(function (a) { textos.appendChild(el('p', 'ga-aviso', a)); });
    corpo.appendChild(textos);
    caixa.appendChild(corpo);

    var oferta = cfg.oferta;
    if (oferta && oferta.url) {
      var box = el('div', 'ga-oferta');
      box.appendChild(el('h3', '', 'Quer ver o mapa inteiro?'));
      box.appendChild(el('p', '',
        'Sol, Lua e Ascendente são só o começo. O ' + oferta.nome + ' mostra todos os planetas, as casas e os ' +
        'aspectos do seu céu, explicados em linguagem simples, num PDF para guardar.'));
      var link = el('a', 'wp-element-button ga-oferta-botao', 'Quero o mapa completo' + (oferta.preco ? ' por ' + oferta.preco : ''));
      link.href = oferta.url;
      box.appendChild(link);
      caixa.appendChild(box);
    }

    if (r.email_enviado) {
      caixa.appendChild(el('p', 'ga-aviso ga-res-email', 'Também mandamos este resumo para o seu email. Se não achar, olhe no spam ou em Promoções.'));
    }
    return caixa;
  }

  // ---------- Página de resultado ----------
  var pagina = document.getElementById('ga-resultado-pagina');
  if (pagina) {
    var guardado = null;
    try { guardado = JSON.parse(sessionStorage.getItem(CHAVE) || 'null'); } catch (e) { guardado = null; }
    if (guardado && guardado.resumo) {
      desenhar(pagina, guardado.resumo, true);
      var p = el('p', 'ga-res-refazer');
      var a = el('a', '', 'Fazer outro mapa');
      a.href = guardado.origem || '/';
      p.appendChild(a);
      pagina.appendChild(p);
    } else {
      pagina.innerHTML = '';
      pagina.appendChild(el('p', 'ga-res-vazio', 'Ainda não há um mapa para mostrar aqui. Preencha os seus dados de nascimento para ver o seu mapa grátis.'));
      var voltar = el('a', 'wp-element-button', 'Fazer meu mapa grátis');
      voltar.href = document.referrer && document.referrer.indexOf(location.host) !== -1 ? document.referrer : '/';
      pagina.appendChild(voltar);
    }
  }

  // ---------- Formulário ----------
  var form = document.getElementById('ga-form-gratis');
  var caixa = document.getElementById('ga-resultado');
  var erro = document.getElementById('ga-erro');
  var botao = document.getElementById('ga-enviar');
  if (!form || !caixa) return;

  var carregadoEm = Date.now();

  function mostrarErro(texto) {
    erro.textContent = texto;
    erro.hidden = false;
    erro.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  function valor(nome) {
    var campo = form.elements[nome];
    if (!campo) return '';
    return campo.type === 'checkbox' ? campo.checked : campo.value.trim();
  }

  function mostrarAqui(r) {
    desenhar(caixa, r, false);
    var refazer = el('button', 'ga-refazer', 'Fazer outro mapa');
    refazer.type = 'button';
    refazer.addEventListener('click', function () {
      caixa.hidden = true;
      form.hidden = false;
      form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    var p = el('p');
    p.appendChild(refazer);
    caixa.appendChild(p);
    form.hidden = true;
    caixa.hidden = false;
    caixa.focus();
    caixa.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function concluir(r) {
    if (cfg.urlResultado) {
      try {
        sessionStorage.setItem(CHAVE, JSON.stringify({ resumo: r, origem: location.href }));
        location.href = cfg.urlResultado;
        return true; // mantém o botão em "Calculando…" até a próxima página abrir
      } catch (e) { /* navegador sem sessionStorage: mostra aqui mesmo */ }
    }
    mostrarAqui(r);
    return false;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    erro.hidden = true;
    // formulario.js já cancelou o envio se a cidade não foi escolhida na lista
    if (!form.elements.geonames_id.value) return;
    if (!form.reportValidity()) return;
    if (!valor('email') && !valor('whatsapp')) {
      mostrarErro('Informe um email ou um WhatsApp para receber o resultado.');
      return;
    }

    var dados = {
      nome: valor('nome'),
      data: valor('data'),
      hora: valor('hora'),
      sem_hora: valor('sem_hora'),
      geonames_id: form.elements.geonames_id.value,
      email: valor('email'),
      whatsapp: valor('whatsapp'),
      consentimento: valor('consentimento'),
      site: valor('site'),
      tempo: Date.now() - carregadoEm
    };

    var textoBotao = botao.textContent;
    botao.disabled = true;
    botao.textContent = 'Calculando o seu céu…';
    var indo = false;

    fetch(cfg.urlEnvio, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify(dados)
    })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (corpo) {
          if (!r.ok) throw new Error(corpo.mensagem || 'Não conseguimos calcular o seu mapa agora. Tente de novo em alguns minutos.');
          return corpo;
        });
      })
      .then(function (r) { indo = concluir(r); })
      .catch(function (falha) {
        mostrarErro(falha.message || 'Sem conexão. Confira a internet e tente de novo.');
      })
      .then(function () {
        if (indo) return;
        botao.disabled = false;
        botao.textContent = textoBotao;
      });
  });

  // Voltou para o formulário pelo botão "voltar" do navegador: reativa o botão.
  window.addEventListener('pageshow', function () {
    botao.disabled = false;
    botao.textContent = 'Ver meu mapa grátis';
  });
})();
