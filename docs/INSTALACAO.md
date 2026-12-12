# Como colocar o serviço no ar

Guia para o VPS da InterServer (Ubuntu 24.04). Leva uns 30 minutos na primeira vez.
Você só precisa copiar e colar comandos.

> **Regra de ouro:** senhas e chaves (Brevo, segredo do webhook) só vão no arquivo de
> configuração **dentro do servidor**. Nunca em chats, emails ou no GitHub.

## 1. Preparar as contas

**GeoNames**
1. Entre em <https://www.geonames.org/manageaccount> com a sua conta.
2. Clique em **"Click here to enable"** em *Free Web Services*. Sem isso a busca de cidades não funciona.
3. Anote só o **nome de usuário** (não é senha).

**Brevo**
1. Em **Senders, Domains & Dedicated IPs > Domains**, adicione `guiaastral.shop`.
   A Brevo mostra alguns registros DNS (TXT de verificação, DKIM e DMARC):
   cadastre-os no painel de DNS do seu domínio e clique em verificar.
   Isso faz os emails chegarem na caixa de entrada e não no spam.
2. Em **SMTP & API > API Keys**, gere uma chave chamada `servico-guiaastral`.
   Não copie para lugar nenhum ainda: você vai colar direto no servidor no passo 4.
3. Em **Security > Authorised IPs**, adicione o IP do seu VPS (ou desative o bloqueio por IP),
   senão a Brevo recusa os envios vindos do servidor.

## 2. Apontar um subdomínio para o VPS

No painel de DNS de `guiaastral.shop`, crie um registro:

| Tipo | Nome | Valor |
|---|---|---|
| A | `servico` | IP do seu VPS (está no painel da InterServer) |

Assim o serviço fica em `https://servico.guiaastral.shop`. Pode levar alguns minutos para valer.

**Se o DNS estiver no Cloudflare:** deixe esse registro com a **nuvem cinza** ("DNS only"),
não laranja. O próprio servidor emite o certificado HTTPS, e o proxy do Cloudflare atrapalha isso.

## 3. Entrar no servidor e instalar

O servidor baixa o código direto do GitHub, então o repositório precisa ser **público**
(isso também cumpre a licença AGPL). No GitHub: *Settings > General > Danger Zone >
Change visibility > Public*. Os textos, a logo e as chaves não ficam no repositório.

No Windows, abra o **PowerShell** e conecte (troque pelo IP do VPS):

```
ssh root@IP_DO_VPS
```

Já dentro do servidor:

```
curl -fsSL https://raw.githubusercontent.com/gdinizcastro/GuiaAstral/main/deploy/instalar.sh -o instalar.sh
bash instalar.sh servico.guiaastral.shop
```

O instalador coloca tudo no lugar, gera sozinho um `SEGREDO_WEBHOOK` e liga o HTTPS.

## 4. Preencher a configuração

```
nano /etc/guiaastral/guiaastral.env
```

Preencha `GEONAMES_USUARIO`, `BREVO_CHAVE_API` (cole a chave gerada na Brevo) e `EMAIL_ADMIN`.
Salve com **Ctrl+O**, Enter, e saia com **Ctrl+X**. Depois:

```
systemctl restart guiaastral
```

## 5. Enviar a logo e os textos

A logo vai em `/var/lib/guiaastral/marca/logo.png` e os textos em `/var/lib/guiaastral/textos/`.
No PowerShell **do seu computador** (não do servidor), dentro da pasta do projeto:

```
scp Logotipo.png root@IP_DO_VPS:/var/lib/guiaastral/marca/logo.png
```

## 6. Testar

- Navegador: <https://servico.guiaastral.shop/saude> deve mostrar `{"ok":true,...}`.
- Busca de cidades: <https://servico.guiaastral.shop/cidades?q=Campinas>.
- PDF de teste, no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral gerar --nome "Teste" --data 1990-05-21 --hora 08:15 --cidade "Belo Horizonte" --pais BR --saida /var/lib/guiaastral/dados/teste.pdf'
```

## 7. Instalar o plugin no WordPress

1. Baixe o arquivo `guiaastral-mapa.zip` (eu te mando pronto; ele também sai em cada execução
   dos testes no GitHub, em *Actions > testes > Artifacts*).
2. No painel do WordPress: **Plugins > Adicionar novo > Enviar plugin**, escolha o zip e ative.
3. Em **WooCommerce > GuiaAstral**:
   - *Endereço do serviço*: `https://servico.guiaastral.shop`
   - *Segredo do webhook*: veja no servidor com `grep SEGREDO /etc/guiaastral/guiaastral.env`
     e copie de uma janela para a outra (sem passar por chats ou emails).
   - Clique em **Testar conexão com o serviço**. Deve aparecer "Tudo certo".
4. Crie o produto: **Produtos > Adicionar novo**, nome "Mapa Astral Completo", preço R$ 89,90,
   marque **Virtual** e publique. Depois, em **WooCommerce > GuiaAstral**, marque o produto em
   **Produtos de mapa astral** e salve.
5. Faça uma compra de teste (dá para usar um cupom de 100% ou o modo de teste do Mercado Pago)
   e confira se o PDF chega no seu email.

## 8. Mapa grátis (captura de email e WhatsApp)

1. **Brevo:** em **Contatos > Listas**, crie a lista `Mapa grátis` e anote o número (ID) dela.
   Em **Contatos > Configurações > Atributos de contato**, veja como se chama o atributo do
   primeiro nome (`NOME` ou `FIRSTNAME`) e se existe `WHATSAPP`. Se não existir, crie um atributo
   de texto chamado `WHATSAPP`.
2. **Servidor** (rode no SSH, conectado ao servidor): abra a configuração com
   `nano /etc/guiaastral/guiaastral.env`, acrescente no fim as linhas abaixo (troque o 0 pelo ID
   da lista), salve com Ctrl+O, Enter, Ctrl+X e reinicie com `systemctl restart guiaastral`.

   ```
   BREVO_LISTA_LEADS=0
   BREVO_ATRIBUTO_NOME=NOME
   BREVO_ATRIBUTO_WHATSAPP=WHATSAPP
   ```
3. **WordPress:** crie a página do resultado (ex.: "Seu mapa astral grátis", endereço `/mapa-astral-gratis/resultado/`) com um bloco **Shortcode** `[guiaastral_mapa_gratis_resultado]` e o modelo "Página larga". Depois crie a página do formulário (ex.: "Mapa Astral Grátis", endereço `/mapa-astral-gratis/`),
   adicione um bloco **Shortcode** com `[guiaastral_mapa_gratis]` e publique.
4. Faça um teste com o seu email: o resumo aparece na página, chega por email e o contato
   aparece na lista da Brevo. Uma cópia de todos os contatos fica no servidor, em
   `/var/lib/guiaastral/dados/leads.jsonl`.

O resumo usa o primeiro parágrafo dos textos completos (Sol, Lua e Ascendente). Para escrever um
resumo próprio, crie o arquivo em `textos/resumo/` com o mesmo caminho, por exemplo
`textos/resumo/planeta-signo/sol-aries.md`.

## 9. Sinastria amorosa (duas pessoas)

1. **Textos:** com o FileZilla, envie a pasta `textos/sinastria` inteira para
   `/var/lib/guiaastral/textos/sinastria` (são 136 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --sinastria'`
   (deve mostrar 136 de 136).
2. **WordPress:** crie o produto **Produtos > Adicionar novo**, nome "Sinastria Amorosa",
   endereço (slug) `sinastria-amorosa`, preço R$ 69,90, marque **Virtual** e publique. Em
   **WooCommerce > GuiaAstral**, marque o produto em **Produtos de sinastria** (e não em
   Produtos de mapa astral) e salve.
3. Faça uma compra de teste: a página do produto pede os dados das duas pessoas e o PDF chega
   por email com o nome "Sinastria - Fulano e Ciclano.pdf".

Para gerar uma sinastria de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral sinastria --nome "Ana" --data 1990-05-21 --hora 08:15 --cidade "Recife" --nome2 "Bruno" --data2 1988-11-02 --hora2 22:40 --cidade2 "Belo Horizonte" --pais BR --saida /var/lib/guiaastral/dados/sinastria-teste.pdf'
```

## 10. Revolução Solar (o ano de aniversário a aniversário)

1. **Textos:** com o FileZilla, envie a pasta `textos/revolucao` inteira para
   `/var/lib/guiaastral/textos/revolucao` (são 112 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --revolucao'`
   (deve mostrar 112 de 112).
2. **WordPress:** atualize o plugin para a versão 0.6.0. Crie o produto **Produtos > Adicionar
   novo**, nome "Revolução Solar", endereço (slug) `revolucao-solar`, preço R$ 79,90, marque
   **Virtual** e publique. Em **WooCommerce > GuiaAstral**, marque o produto em **Produtos de
   revolução solar** (e em nenhuma outra lista) e salve.
3. A página do produto pede os dados de nascimento com a **hora obrigatória**, o ano do
   aniversário e a cidade onde a pessoa vai estar no aniversário (se não souber, a cidade onde
   mora). O PDF chega por email com o nome "Revolução Solar 2027 - Fulana.pdf".

Para gerar uma revolução solar de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral revolucao --nome "Ana" --data 1990-05-21 --hora 08:15 --cidade "Recife" --ano 2027 --cidade-aniversario "São Paulo" --pais BR --saida /var/lib/guiaastral/dados/revolucao-teste.pdf'
```

## 11. Previsões do Ano (janeiro a dezembro, mês a mês)

1. **Textos:** com o FileZilla, envie a pasta `textos/previsoes` inteira para
   `/var/lib/guiaastral/textos/previsoes` (são 145 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --previsoes'`
   (deve mostrar 145 de 145).
2. **WordPress:** atualize o plugin para a versão 0.7.0. Crie o produto **Produtos > Adicionar
   novo**, nome "Previsões do Ano", endereço (slug) `previsoes-do-ano`, preço R$ 79,90, marque
   **Virtual** e publique. Em **WooCommerce > GuiaAstral**, marque o produto em **Produtos de
   previsões do ano** (e em nenhuma outra lista) e salve.
3. A página do produto pede os dados de nascimento (hora opcional) e o ano (este ou o próximo).
   O PDF chega por email com o nome "Previsões 2027 - Fulana.pdf".

Para gerar previsões de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral previsoes --nome "Ana" --data 1990-05-21 --hora 08:15 --cidade "Recife" --ano 2027 --pais BR --saida /var/lib/guiaastral/dados/previsoes-teste.pdf'
```

## 12. Mapa do Dinheiro (leitura do mapa natal sobre dinheiro e trabalho)

1. **Textos:** com o FileZilla, envie a pasta `textos/dinheiro` inteira para
   `/var/lib/guiaastral/textos/dinheiro` (são 126 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --dinheiro'`
   (deve mostrar 126 de 126).
2. **WordPress:** atualize o plugin para a versão 0.10.0 e o tema para a 1.0.11. Crie o produto
   **Produtos > Adicionar novo**, nome "Mapa do Dinheiro", endereço (slug) `mapa-do-dinheiro`,
   preço R$ 79,90, marque **Virtual** e publique. Em **WooCommerce > GuiaAstral**, marque o
   produto em **Produtos de mapa do dinheiro** (e em nenhuma outra lista) e salve.
3. A página do produto pede os dados de nascimento com a **hora obrigatória** (sem ela não há
   casas nem Parte da Fortuna). O PDF chega por email com o nome "Mapa do Dinheiro - Fulana.pdf".
   O PDF deixa claro que é leitura simbólica, sem promessa de ganhos e sem aconselhamento financeiro.

Para gerar um Mapa do Dinheiro de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral dinheiro --nome "Ana" --data 1990-05-21 --hora 08:15 --cidade "Recife" --pais BR --saida /var/lib/guiaastral/dados/dinheiro-teste.pdf'
```

## 13. Mapa da Sexualidade (leitura do mapa natal sobre afeto, desejo e intimidade, 18+)

1. **Textos:** com o FileZilla, envie a pasta `textos/sexualidade` inteira para
   `/var/lib/guiaastral/textos/sexualidade` (são 120 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --sexualidade'`
   (deve mostrar 120 de 120).
2. **WordPress:** atualize o plugin para a versão 0.11.0 e o tema para a 1.0.12. Crie o produto
   **Produtos > Adicionar novo**, nome "Mapa da Sexualidade", endereço (slug) `mapa-da-sexualidade`,
   preço R$ 79,90, marque **Virtual** e publique. Em **WooCommerce > GuiaAstral**, marque o
   produto em **Produtos de mapa da sexualidade** (e em nenhuma outra lista) e salve.
3. É um conteúdo **18+**: a página do produto mostra um aviso, pede a hora de nascimento
   (obrigatória) e uma caixa "Confirmo que tenho 18 anos ou mais". O plugin e o serviço recusam
   datas de nascimento de menores de 18 anos. O PDF chega por email com o nome
   "Mapa da Sexualidade - Fulana.pdf" e traz o aviso de conteúdo adulto na capa e no fim.

Para gerar um Mapa da Sexualidade de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral sexualidade --nome "Ana" --data 1990-05-21 --hora 08:15 --cidade "Recife" --pais BR --saida /var/lib/guiaastral/dados/sexualidade-teste.pdf'
```

## 14. Tiragem de Tarot (5 cartas, sem dados de nascimento)

1. **Textos:** com o FileZilla, envie a pasta `textos/tarot` inteira para
   `/var/lib/guiaastral/textos/tarot` (são 410 arquivos `.md`). Depois, rode no SSH
   (conectado ao servidor): `chown -R guiaastral: /var/lib/guiaastral/textos` e confira com
   `sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral textos --tarot'`
   (deve mostrar 410 de 410).
2. **WordPress:** atualize o plugin para a versão 0.12.0 e o tema para a 1.0.13. Crie o produto
   **Produtos > Adicionar novo**, nome "Tiragem de Tarot", endereço (slug) `tiragem-de-tarot`,
   preço R$ 59,90, marque **Virtual** e publique. Em **WooCommerce > GuiaAstral**, marque o
   produto em **Produtos de tiragem de tarot** (e em nenhuma outra lista) e salve.
3. A página do produto pede só **nome, tema e pergunta (opcional)**, sem data nem cidade de
   nascimento. As 5 cartas são sorteadas quando o pedido é processado; se o pedido for reenviado,
   saem as mesmas cartas. O baralho (78 cartas) e as ilustrações são originais e ficam no código.

Para gerar uma Tiragem de Tarot de teste direto no servidor:

```
sudo -u guiaastral bash -c 'set -a; . /etc/guiaastral/guiaastral.env; /opt/guiaastral/.venv/bin/guiaastral tarot --nome "Ana" --tema amor --pergunta "O que preciso entender?" --saida /var/lib/guiaastral/dados/tarot-teste.pdf'
```

## Atualizar depois de uma mudança no GitHub

```
bash /opt/guiaastral/deploy/instalar.sh servico.guiaastral.shop
```

## Quando algo der errado

```
systemctl status guiaastral          # está rodando?
journalctl -u guiaastral -n 100      # últimas mensagens do serviço
```

Se um mapa falhar, você recebe um email em `EMAIL_ADMIN` com o motivo.

## 15. Combos (dois produtos juntos por um preço especial)

1. No painel do WordPress, menu **Combos** > **Adicionar combo**.
2. Dê um nome (ex.: "Combo Mapa Astral + Sinastria"), marque os produtos e informe o preço do conjunto (ex.: 139,90). O painel mostra quanto o cliente economiza.
3. Publique. Quando todos os produtos do combo estiverem no carrinho, o desconto aparece sozinho como "Combo: ..." nos totais. Para desligar, volte o combo para rascunho.
4. Páginas dos produtos e o carrinho mostram "adicione X e pague menos".
5. Na primeira abertura do painel (com os produtos marcados em WooCommerce > GuiaAstral), o plugin cria "Mapa Astral + Sinastria" e "Mapa do Dinheiro + Mapa da Sexualidade" a R$ 139,90. Se já estiver tudo marcado, abra o painel uma vez e confira em **Combos**.
6. Cupons de desconto continuam funcionando em cima dos produtos; o desconto do combo é somado a eles.
7. Página inicial: o tema 1.0.14 mostra a seção "Combos com preço especial" logo depois de "Nossas soluções" (shortcode `[guiaastral_combos]`). Ela some sozinha se não houver combos publicados. Instale o tema 1.0.14 junto com o plugin 0.13.0.

## 16. Receba todo dia, lista da Brevo para clientes (plugin 0.14.0)

**No servidor** (rode no SSH, conectado ao servidor):

1. Atualize o serviço: `bash /opt/guiaastral/deploy/instalar.sh servico.guiaastral.shop`
2. Confira o arquivo de configuração: `sudo nano /etc/guiaastral/guiaastral.env`. Acrescente (se não existir):
   - `BREVO_LISTA_CLIENTES=3` (lista "Segunda Compra"; já é o padrão)
   - `HORA_ENVIO_DIARIO=7` (horário de Brasília; já é o padrão)
   - `BREVO_LISTA_DIARIO=` com o número de uma lista da Brevo (opcional, só para você ver quem assinou; crie uma lista "Receba todo dia" e copie o número). Deixe 0 para não usar.
3. Reinicie: `sudo systemctl restart guiaastral`

**No WordPress:**

4. Plugins > Adicionar novo > Enviar plugin: envie `guiaastral-mapa-0.15.0.zip` e substitua a versão atual.
5. O plugin cria sozinho (ao abrir o painel) a página **Receba todo dia** (`/receba-todo-dia/`)
6. Limpe o cache do LiteSpeed. O card "Quero receber" da página inicial passa a levar para `/receba-todo-dia/`.
7. Política de privacidade: copie o texto novo de `paginas-legais/politica-de-privacidade.md` (menu Configurações > Privacidade, ou a página da política) para o site.

**Como funciona:**

- A pessoa informa nome, e-mail e signo e marca a autorização. Ela recebe na hora um e-mail de boas-vindas com o horóscopo de hoje e, depois, o do signo dela todo dia a partir das 7h (Brasília). Todo e-mail tem o link de cancelar (um clique, sem login).
- As inscrições ficam no servidor (arquivo `inscritos.sqlite3`). Teste: inscreva um e-mail seu e confira o e-mail de boas-vindas. Para testar o envio das 7h, no dia seguinte confira a caixa de entrada.
- Atenção ao limite do plano grátis da Brevo (300 e-mails por dia): a partir de ~300 inscritos, passe para um plano pago.
- Todo pedido pago (qualquer produto) coloca o e-mail do cliente na lista #3 da Brevo, sem duplicar. Em cada pedido aparece a nota "Email do cliente adicionado à lista da Brevo". Se falhar, o plugin tenta de novo sozinho. O checkout avisa que o e-mail recebe novidades.

**E-mail de teste do Receba todo dia (plugin 0.15.0):**

- Atualize o serviço (rode no SSH, conectado ao servidor): `bash /opt/guiaastral/deploy/instalar.sh servico.guiaastral.shop` e depois `sudo systemctl restart guiaastral`.
- Instale o plugin 0.15.0 e abra **WooCommerce > Receba todo dia**. Confira o e-mail (vem preenchido com o seu), escolha um signo e clique em **Enviar e-mail de teste**. O e-mail chega em segundos, igual ao dos inscritos. Ninguém é inscrito por causa do teste.
- Alternativa pelo SSH (conectado ao servidor): `set -a; . /etc/guiaastral/guiaastral.env; set +a; /opt/guiaastral/.venv/bin/guiaastral diario-teste --para SEUEMAIL --signo leao`

**Produto em destaque no e-mail do horóscopo (só no serviço, sem mudar plugin):**

1. Atualize o serviço (rode no SSH, conectado ao servidor): `bash /opt/guiaastral/deploy/instalar.sh servico.guiaastral.shop`
2. Reinicie (rode no SSH, conectado ao servidor): `sudo systemctl restart guiaastral`
3. Pronto. Todo e-mail do horóscopo (e o de boas-vindas) ganha, antes do "Com carinho", um cartão escuro com um produto e o botão "Quero conhecer · preço". O produto muda todo dia e é diferente de um signo para o outro, passando por Mapa Astral, Sinastria, Previsões, Mapa do Dinheiro, Revolução Solar, Tarot e o combo Mapa Astral + Sinastria. O Mapa da Sexualidade (18+) não aparece. Os links levam `utm_source=email` para você ver as vendas na origem. Para ver, mande um e-mail de teste em WooCommerce > Receba todo dia.
4. Para mudar preço, texto ou a lista, crie (via FileZilla) o arquivo `promos.json` dentro da pasta de dados do serviço (`/var/lib/guiaastral/dados/`), no formato `[{"nome": "Mapa Astral Completo", "frase": "Texto curto.", "preco": "R$ 89,90", "caminho": "/produto/mapa-astral-completo/", "simbolo": "☉"}]` com um objeto por produto. Se o arquivo não existir ou estiver errado, vale a lista padrão.

Combos em etapas (plugin 0.15.1): cada produto pede dados de nascimento na própria página, então o combo é montado passo a passo. "Quero o combo" abre o primeiro produto; ao adicionar, o cliente vai para o próximo produto do combo e depois para o carrinho, onde o desconto aparece.
