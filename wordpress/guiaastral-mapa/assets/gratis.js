/* Mapa grátis: envia o formulário e mostra o resumo. Sem dependências.
   A busca de cidades e a opção "não sei a hora" vêm de formulario.js. */
(function () {
  'use strict';

  var form = document.getElementById('ga-form-gratis');
  var caixa = document.getElementById('ga-resultado');
  var erro = document.getElementById('ga-erro');
  var botao = document.getElementById('ga-enviar');
  if (!form || !caixa || !window.GuiaAstralGratis) return;

  var carregadoEm = Date.now();

  function el(tag, classe, texto) {
    var e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texto) e.textContent = texto;
    return e;
  }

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

  function mostrarResultado(r) {
    caixa.innerHTML = '';
    var primeiroNome = (r.nome || '').split(' ')[0];
    caixa.appendChild(el('h2', '', primeiroNome ? primeiroNome + ', este é o seu céu' : 'Este é o seu céu'));
    caixa.appendChild(el('p', 'ga-nascimento', r.nascimento));

    if (r.roda) {
      var img = el('img', 'ga-roda');
      img.src = r.roda;
      img.alt = 'Roda do seu mapa astral';
      img.width = 420;
      img.height = 420;
      caixa.appendChild(img);
    }

    (r.itens || []).forEach(function (item) {
      var bloco = el('div', 'ga-item');
      bloco.appendChild(el('h3', '', (item.simbolo ? item.simbolo + ' ' : '') + item.titulo));
      bloco.appendChild(el('p', 'ga-sub', item.subtitulo));
      if (item.texto) bloco.appendChild(el('p', '', item.texto));
      caixa.appendChild(bloco);
    });

    if (r.elemento_dominante) {
      caixa.appendChild(el('p', 'ga-aviso',
        'Elemento que mais aparece no seu mapa: ' + r.elemento_dominante.nome +
        ' (' + r.elemento_dominante.porcentagem + '%).'));
    }
    (r.avisos || []).forEach(function (a) { caixa.appendChild(el('p', 'ga-aviso', a)); });

    var oferta = GuiaAstralGratis.oferta;
    if (oferta && oferta.url) {
      var box = el('div', 'ga-oferta');
      box.appendChild(el('h3', '', 'Quer ver o mapa inteiro?'));
      box.appendChild(el('p', '',
        'Sol, Lua e Ascendente são só o começo. O ' + oferta.nome + ' mostra todos os planetas, as casas e os ' +
        'aspectos do seu céu, explicados em linguagem simples, num PDF para guardar.'));
      var link = el('a', 'wp-element-button', 'Quero o mapa completo' + (oferta.preco ? ' por ' + oferta.preco : ''));
      link.href = oferta.url;
      box.appendChild(link);
      caixa.appendChild(box);
    }

    if (r.email_enviado) {
      caixa.appendChild(el('p', 'ga-aviso', 'Também mandamos este resumo para o seu email. Se não achar, olhe no spam ou em Promoções.'));
    }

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

    fetch(GuiaAstralGratis.urlEnvio, {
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
      .then(mostrarResultado)
      .catch(function (falha) {
        mostrarErro(falha.message || 'Sem conexão. Confira a internet e tente de novo.');
      })
      .then(function () {
        botao.disabled = false;
        botao.textContent = textoBotao;
      });
  });
})();
