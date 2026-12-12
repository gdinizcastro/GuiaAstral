/* Service worker do GuiaAstral (versão __VERSAO__).
 * Servido pelo plugin em /?guiaastral_sw=1 com escopo "/".
 * - Página offline quando a internet cai (só páginas; nada da loja fica guardado).
 * - Notificações push: mostra e, ao tocar, abre o link no app/site.
 */
'use strict';

var CACHE = 'guiaastral-__VERSAO__';
var OFFLINE = '__OFFLINE__';
var ICONE = '__ICONE__';
var BADGE = '__BADGE__';
var APP = '__APP__';
var REST = '__REST__';
var CHAVE = '__CHAVE__';

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return c.addAll([OFFLINE, ICONE]);
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (nomes) {
      return Promise.all(nomes.filter(function (n) {
        return n.indexOf('guiaastral-') === 0 && n !== CACHE;
      }).map(function (n) { return caches.delete(n); }));
    }).then(function () { return self.clients.claim(); })
  );
});

// Só navegações: tenta a rede; sem rede, mostra a página offline.
self.addEventListener('fetch', function (e) {
  if (e.request.mode !== 'navigate' || e.request.method !== 'GET') return;
  e.respondWith(
    fetch(e.request).catch(function () {
      return caches.match(OFFLINE);
    })
  );
});

self.addEventListener('push', function (e) {
  var d = {};
  try { d = e.data ? e.data.json() : {}; } catch (erro) { d = { texto: e.data ? e.data.text() : '' }; }
  var titulo = d.titulo || 'GuiaAstral';
  e.waitUntil(self.registration.showNotification(titulo, {
    body: d.texto || '',
    icon: d.icone || ICONE,
    badge: BADGE,
    tag: d.tag || undefined,
    renotify: !!d.tag,
    lang: 'pt-BR',
    data: { url: d.url || APP }
  }));
});

self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  var url = (e.notification.data && e.notification.data.url) || APP;
  e.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (janelas) {
      for (var i = 0; i < janelas.length; i++) {
        var j = janelas[i];
        if ('navigate' in j && 'focus' in j) {
          return j.focus().then(function (f) { return f.navigate(url); }).catch(function () {
            return self.clients.openWindow(url);
          });
        }
      }
      return self.clients.openWindow(url);
    })
  );
});

// O navegador às vezes troca a assinatura sozinho: avisa o site para não perder o aparelho.
self.addEventListener('pushsubscriptionchange', function (e) {
  if (!CHAVE) return;
  var antigo = e.oldSubscription ? e.oldSubscription.endpoint : null;
  e.waitUntil(
    self.registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: chaveEmBytes(CHAVE) })
      .then(function (s) {
        var j = s.toJSON();
        return fetch(REST, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ endpoint: j.endpoint, p256dh: j.keys.p256dh, auth: j.keys.auth, antigo: antigo, boas_vindas: false })
        });
      })
  );
});

function chaveEmBytes(b64) {
  var pad = '='.repeat((4 - (b64.length % 4)) % 4);
  var bruto = atob((b64 + pad).replace(/-/g, '+').replace(/_/g, '/'));
  var saida = new Uint8Array(bruto.length);
  for (var i = 0; i < bruto.length; i++) saida[i] = bruto.charCodeAt(i);
  return saida;
}
