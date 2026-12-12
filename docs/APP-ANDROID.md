# App Android do GuiaAstral (PWA + Play Store) e notificações push

O app é o próprio site, aberto em tela cheia dentro de um app Android (Trusted Web Activity, TWA).
Tudo o que muda no site aparece no app na hora, sem publicar versão nova na Play Store.

## Por que TWA (e não Capacitor)

- O conteúdo é o site: TWA abre o site no motor do Chrome, com login, carrinho e cache iguais.
- As notificações funcionam com Web Push (o mesmo do site), sem Firebase no app nem SDK nativo.
- O app é gerado pelo PWABuilder no navegador. Não precisa instalar Android Studio.
- Capacitor só compensaria se o app precisasse de recursos nativos que a web não tem.

## Como as peças se encaixam

```
Celular (app TWA ou navegador)
  │  service worker /?guiaastral_sw=1  (push + página offline)
  │  /app/  (tela inicial: horóscopo do signo, energias, mapa grátis, leituras, blog)
  ▼
WordPress (plugin guiaastral-mapa 0.16.0)
  │  REST /wp-json/guiaastral/v1/push/inscrever | cancelar   (limite 30/h por IP)
  │  WooCommerce > App e notificações  (avisos manuais, configuração do app)
  │  /?guiaastral_manifest=1  e  /.well-known/assetlinks.json
  ▼  chamadas assinadas (HMAC, igual aos pedidos)
Serviço Python (VPS)
  │  push.py: chaves VAPID (criadas sozinhas em PASTA_DADOS/vapid-privada.pem)
  │  push.sqlite3: aparelho, signo, origem (app/site), último envio
  │  agendador: horóscopo do dia por push a partir de HORA_PUSH_DIARIO (padrão 7h)
  ▼
Serviço de push do navegador (FCM no Android/Chrome) → notificação no celular
```

Rotas novas do serviço: `GET /push/chave` (pública), `POST /push/inscrever`, `POST /push/cancelar`,
`POST /push/enviar`, `GET /push/resumo` (assinadas). Só aceita endereços dos serviços de push
conhecidos (FCM, Mozilla, Apple, Windows) e links do próprio site.

## Modo app

Quando o site é aberto pelo app (link com `?origem=app` ou referrer `android-app://`), a sessão do
navegador ganha a classe `ga-app` no `<html>`. O CSS e o JS do plugin então:

- mostram a barra de navegação de baixo (Hoje, Signos, Mapa grátis, Leituras, Blog);
- escondem a faixa "Em breve: o app" e o carrinho;
- escondem o Mapa da Sexualidade (18+), se a opção estiver marcada (padrão);
- conforme a opção "Produtos dentro do app": **vitrine** (padrão: sem preço nem compra, aviso
  "disponível no site"), **completa** ou **esconder**.

Tudo é feito no navegador, por isso funciona com o cache do LiteSpeed. No site normal nada muda.

Motivo da vitrine: a política de pagamentos da Google Play exige o faturamento do Google para
produtos digitais vendidos dentro do app. No Brasil, as novas regras (links e pagamentos externos)
estão previstas só para 30/09/2027. A chave no painel permite mudar sem publicar app novo.

## Gerar o app (PWABuilder)

1. Instale o plugin 0.16.0 e atualize o servidor (`instalar.sh`).
2. Em https://www.pwabuilder.com digite `https://guiaastral.shop/app/` e clique em *Package for stores* > *Android* > *Generate Package*, com as opções:
   - Package ID: `shop.guiaastral.app`
   - App name: `GuiaAstral: Horóscopo e Mapa Astral` · Short name: `GuiaAstral`
   - Start URL: `/app/?origem=app`
   - Notification delegation: **Enabled** · Display mode: Standalone
   - Signing key: *Create new*
3. O zip traz o `.aab` (para a Play Store), um `.apk` de teste, o `signing.keystore` e a senha
   (`signing-key-info.txt`). **Guarde o keystore e a senha**: sem eles não dá para atualizar o app.
4. Copie a impressão digital SHA-256 do `assetlinks.json` do zip para WooCommerce > App e
   notificações > Impressões digitais. Depois de subir na Play Console, cole também a da Play App
   Signing (Configuração > Integridade do app). Confira em `/.well-known/assetlinks.json`.

Se `/.well-known/assetlinks.json` der 404 na hospedagem, envie o arquivo pelo gerenciador de
arquivos da hospedagem para a pasta `public_html/.well-known/`.
