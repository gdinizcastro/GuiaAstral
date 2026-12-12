/* Busca de cidade com sugestões e opção "não sei a hora". Sem dependências.
   Cada pessoa do formulário é um <fieldset class="ga-pessoa" data-prefixo="ga">
   (na sinastria há um segundo, com prefixo "ga2"). */
(function () {
  'use strict';
  if (!window.GuiaAstral) return;
  document.querySelectorAll('.ga-pessoa[data-prefixo]').forEach(function (bloco) {
    iniciar(bloco.getAttribute('data-prefixo'));
  });
  anoDoAniversario();

  /* Revolução Solar: sugere o ano do próximo aniversário, até a pessoa escolher outro.
     Se o aniversário foi há menos de 30 dias, sugere o deste ano (o ciclo acabou de começar). */
  function anoDoAniversario() {
    var ano = document.getElementById('ga3-ano');
    var data = document.getElementById('ga-data');
    if (!ano || !data) return;
    var mexeu = false;
    ano.addEventListener('change', function () { mexeu = true; });
    data.addEventListener('change', function () {
      var partes = (data.value || '').split('-');
      if (mexeu || partes.length !== 3) return;
      var hoje = new Date();
      var anoAtual = hoje.getFullYear();
      var aniversario = new Date(anoAtual, parseInt(partes[1], 10) - 1, parseInt(partes[2], 10));
      var inicioHoje = new Date(anoAtual, hoje.getMonth(), hoje.getDate());
      var dias = (inicioHoje - aniversario) / 86400000;
      var sugerido = dias > 30 ? anoAtual + 1 : anoAtual;
      if (ano.querySelector('option[value="' + sugerido + '"]')) ano.value = String(sugerido);
    });
  }

  function iniciar(p) {
    var campo = document.getElementById(p + '-cidade');
    var idGeo = document.getElementById(p + '-geonames-id');
    var lista = document.getElementById(p + '-sugestoes');
    var semHora = document.getElementById(p + '-sem-hora');
    var hora = document.getElementById(p + '-hora');
    var avisoHora = document.getElementById(p + '-aviso-hora');
    if (!campo || !idGeo || !lista) return;

    // ---------- Hora desconhecida ----------
    function atualizarHora() {
      var marcado = semHora.checked;
      hora.disabled = marcado;
      hora.required = !marcado;
      if (marcado) hora.value = '';
      avisoHora.hidden = !marcado;
    }
    if (semHora && hora) {
      semHora.addEventListener('change', atualizarHora);
      atualizarHora();
    }

    // ---------- Cidades ----------
    var espera = null;
    var ultimaBusca = '';
    var resultados = [];
    var ativo = -1;
    var escolhida = idGeo.value ? campo.value : '';

    function fechar() {
      lista.hidden = true;
      lista.innerHTML = '';
      campo.setAttribute('aria-expanded', 'false');
      ativo = -1;
    }

    function mostrarMensagem(texto) {
      lista.innerHTML = '';
      var li = document.createElement('li');
      li.className = 'ga-mensagem';
      li.textContent = texto;
      lista.appendChild(li);
      lista.hidden = false;
    }

    function escolher(i) {
      var c = resultados[i];
      if (!c) return;
      campo.value = c.descricao;
      idGeo.value = c.geonames_id;
      escolhida = c.descricao;
      campo.setCustomValidity('');
      fechar();
    }

    function marcarAtivo(i) {
      var itens = lista.querySelectorAll('li[role="option"]');
      itens.forEach(function (li, n) { li.setAttribute('aria-selected', n === i ? 'true' : 'false'); });
      ativo = i;
    }

    function desenhar() {
      lista.innerHTML = '';
      if (!resultados.length) {
        mostrarMensagem('Nenhuma cidade encontrada. Confira a grafia.');
        return;
      }
      resultados.forEach(function (c, i) {
        var li = document.createElement('li');
        li.setAttribute('role', 'option');
        li.id = p + '-opcao-' + i;
        li.textContent = c.descricao;
        li.addEventListener('mousedown', function (e) { e.preventDefault(); escolher(i); });
        lista.appendChild(li);
      });
      lista.hidden = false;
      campo.setAttribute('aria-expanded', 'true');
    }

    function buscar(texto) {
      ultimaBusca = texto;
      fetch(GuiaAstral.urlCidades + '?q=' + encodeURIComponent(texto))
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (dados) {
          if (texto !== ultimaBusca) return; // chegou uma resposta antiga
          resultados = dados;
          desenhar();
        })
        .catch(function () {
          mostrarMensagem('A busca de cidades está indisponível agora. Tente de novo em instantes.');
        });
    }

    campo.addEventListener('input', function () {
      // Mudou o texto depois de escolher: precisa escolher de novo na lista.
      if (campo.value !== escolhida) idGeo.value = '';
      clearTimeout(espera);
      var texto = campo.value.trim();
      if (texto.length < 2) { fechar(); return; }
      espera = setTimeout(function () { buscar(texto); }, 300);
    });

    campo.addEventListener('keydown', function (e) {
      var total = resultados.length;
      if (lista.hidden || !total) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); marcarAtivo((ativo + 1) % total); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); marcarAtivo((ativo - 1 + total) % total); }
      else if (e.key === 'Enter' && ativo >= 0) { e.preventDefault(); escolher(ativo); }
      else if (e.key === 'Escape') { fechar(); }
    });

    campo.addEventListener('blur', function () { setTimeout(fechar, 150); });

    // Não deixa enviar sem escolher uma cidade da lista.
    var form = campo.form;
    if (form) {
      form.addEventListener('submit', function (e) {
        if (!idGeo.value) {
          campo.setCustomValidity('Escolha a cidade na lista de sugestões.');
          campo.reportValidity();
          e.preventDefault();
        }
      });
      campo.addEventListener('input', function () { campo.setCustomValidity(''); });
    }
  }
})();
