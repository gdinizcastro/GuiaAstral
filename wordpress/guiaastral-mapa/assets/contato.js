/* Página Contato: envia o formulário sem recarregar a página. */
(function () {
  'use strict';
  var cfg = window.GuiaAstralContato;
  var form = document.getElementById('ga-contato-form');
  if (!cfg || !form) return;

  var inicio = Date.now();
  var erro = document.getElementById('ga-c-erro');
  var botao = document.getElementById('ga-c-enviar');
  var ok = document.getElementById('ga-c-ok');

  function mostrarErro(texto) {
    erro.textContent = texto;
    erro.hidden = false;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    erro.hidden = true;
    var d = new FormData(form);
    var corpo = {
      nome: (d.get('nome') || '').trim(),
      email: (d.get('email') || '').trim(),
      assunto: d.get('assunto') || '',
      mensagem: (d.get('mensagem') || '').trim(),
      site: d.get('site') || '',
      consentimento: d.get('consentimento') ? 1 : 0,
      tempo: Date.now() - inicio
    };
    if (!corpo.nome || !corpo.email || !corpo.mensagem) {
      mostrarErro('Preencha o nome, o email e a mensagem.');
      return;
    }
    botao.disabled = true;
    botao.textContent = 'Enviando…';
    fetch(cfg.urlEnvio, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(corpo)
    })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, j: j }; });
      })
      .then(function (res) {
        if (res.ok) {
          form.hidden = true;
          ok.hidden = false;
          ok.focus();
        } else {
          mostrarErro(res.j.mensagem || 'Não foi possível enviar. Tente de novo.');
        }
      })
      .catch(function () {
        mostrarErro('Sem conexão. Confira a internet e tente de novo.');
      })
      .then(function () {
        botao.disabled = false;
        botao.textContent = 'Enviar mensagem';
      });
  });
})();
