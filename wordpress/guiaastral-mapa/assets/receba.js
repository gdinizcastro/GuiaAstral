/* Receba todo dia: envia o formulário de inscrição. Sem dependências. */
(function () {
  'use strict';
  var cfg = window.GuiaAstralReceba;
  var form = document.getElementById('ga-form-receba');
  if (!cfg || !form) return;

  var ok = document.getElementById('ga-r-ok');
  var erro = document.getElementById('ga-r-erro');
  var botao = document.getElementById('ga-r-enviar');
  var carregadoEm = Date.now();

  function mostrarErro(texto) {
    erro.textContent = texto;
    erro.hidden = false;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    erro.hidden = true;
    if (!form.querySelector('input[name="signo"]:checked')) {
      mostrarErro('Escolha o seu signo.');
      return;
    }
    if (!form.reportValidity()) return;

    var dados = {
      nome: form.elements.nome.value.trim(),
      email: form.elements.email.value.trim(),
      signo: (form.querySelector('input[name="signo"]:checked') || {}).value || '',
      consentimento: form.elements.consentimento.checked,
      site: form.elements.site.value,
      tempo: Date.now() - carregadoEm
    };
    var textoBotao = botao.textContent;
    botao.disabled = true;
    botao.textContent = 'Enviando…';

    fetch(cfg.urlEnvio, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify(dados)
    })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (corpo) {
          if (!r.ok) throw new Error(corpo.mensagem || 'Não conseguimos fazer a sua inscrição agora. Tente de novo em alguns minutos.');
          return corpo;
        });
      })
      .then(function () {
        form.hidden = true;
        ok.hidden = false;
        ok.focus();
      })
      .catch(function (falha) {
        mostrarErro(falha.message || 'Sem conexão. Confira a internet e tente de novo.');
        botao.disabled = false;
        botao.textContent = textoBotao;
      });
  });
})();
