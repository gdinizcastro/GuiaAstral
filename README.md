# GuiaAstral

Serviço que gera o **Mapa Astral em PDF** vendido em [guiaastral.shop](https://guiaastral.shop).

A loja roda em WordPress + WooCommerce (pagamento por Pix e cartão via Mercado Pago).
Quando um pedido é pago, o WordPress avisa este serviço, que:

1. encontra a cidade de nascimento no GeoNames (latitude, longitude e fuso horário, inclusive horários de verão antigos);
2. calcula o mapa natal com a [Kerykeion](https://github.com/g-battaglia/kerykeion) (zodíaco tropical, casas Placidus);
3. desenha a roda astrológica;
4. monta o PDF com os textos de interpretação (WeasyPrint);
5. envia o PDF por email pela Brevo.

```
WordPress/WooCommerce ──(pedido pago, assinado)──> serviço GuiaAstral ──> email com PDF (Brevo)
        ^                                              │
        └──────────(busca de cidades no formulário)────┘
```

## Organização

| Pasta | O que tem |
|---|---|
| `servico/` | O serviço em Python (API, cálculo, PDF, fila de pedidos) |
| `wordpress/guiaastral-mapa/` | Plugin do WordPress: formulário de nascimento, envio do pedido pago, reenvio e download do PDF |
| `servico/guiaastral/modelos/` | Modelo HTML e CSS do PDF |
| `textos_exemplo/` | O formato dos textos de interpretação, com alguns exemplos |
| `deploy/` | Instalador para o VPS (Ubuntu 24.04), serviço systemd e HTTPS com Caddy |
| `docs/INSTALACAO.md` | Passo a passo para colocar no ar |

Os **textos definitivos de interpretação** e a **logo** não ficam neste repositório:
eles ficam no servidor, nas pastas indicadas por `PASTA_TEXTOS` e `PASTA_MARCA`.

## Rodar no seu computador (para testar)

```bash
cd servico
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest

# gerar um PDF de teste sem internet (coordenadas e fuso informados à mão)
guiaastral gerar --nome "Maria Teste" --data 1990-05-21 --hora 08:15 \
  --lat -19.92 --lng -43.94 --fuso America/Sao_Paulo --nome-cidade "Belo Horizonte, MG" \
  --mostrar-faltantes --saida teste.pdf

# ver quantos textos já foram escritos
guiaastral textos --listar
```

O WeasyPrint precisa das bibliotecas Pango no sistema
([instruções](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)).

## API

| Rota | Uso |
|---|---|
| `GET /saude` | Verifica se o serviço está no ar |
| `GET /cidades?q=Campi&pais=BR` | Sugestões de cidades para o formulário |
| `POST /pedidos` | Pedido pago (assinado pelo WordPress) |
| `GET /pedidos/{id}` | Estado do pedido (assinado) |
| `GET /pedidos/{id}/pdf` | PDF gerado, para o download em "Minha conta" (assinado) |

Pedidos são assinados com HMAC-SHA256: o cabeçalho `X-GuiaAstral-Carimbo` leva a hora
atual (segundos desde 1970) e `X-GuiaAstral-Assinatura` leva
`hex(HMAC_SHA256(SEGREDO_WEBHOOK, carimbo + "." + corpo))`. Exemplo de corpo:

```json
{
  "pedido_id": "1234",
  "nome": "Maria Silva",
  "email": "maria@example.com",
  "data_nascimento": "1990-05-21",
  "hora_nascimento": "08:15",
  "cidade": {"geonames_id": 3470127}
}
```

`nome_destinatario` (opcional) é quem recebe o email, quando o mapa é de outra pessoa.
`hora_nascimento` pode ser `null` (hora desconhecida: o mapa sai sem ascendente e casas).
Reenviar o mesmo `pedido_id` não gera um segundo email, a menos que venha `"reenviar": true`.

## Licença

GNU Affero General Public License v3 ou posterior ([LICENSE](LICENSE)), a mesma da
Kerykeion e da Swiss Ephemeris/libephemeris usadas no cálculo. Quem usa o serviço pela
internet tem direito ao código-fonte, que é este repositório.
