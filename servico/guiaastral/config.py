"""Configuração lida de variáveis de ambiente.

No servidor, essas variáveis ficam no arquivo /etc/guiaastral/guiaastral.env
(veja deploy/guiaastral.env.exemplo). Nunca coloque senhas ou chaves no código.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _texto(nome: str, padrao: str = "") -> str:
    return os.environ.get(nome, padrao).strip()


def _inteiro(nome: str, padrao: int) -> int:
    valor = _texto(nome)
    return int(valor) if valor.isdigit() else padrao


@dataclass(frozen=True)
class Config:
    # GeoNames (busca de cidades)
    geonames_usuario: str
    # Brevo (envio de email)
    brevo_chave_api: str
    email_remetente: str
    nome_remetente: str
    email_admin: str
    # Mapa grátis: lista da Brevo que recebe os contatos (0 = não envia para a Brevo)
    brevo_lista_leads: int
    brevo_atributo_nome: str
    # Lista da Brevo que recebe o email de todo cliente que compra (0 = não envia)
    brevo_lista_clientes: int
    # Lista da Brevo que espelha quem assinou o "Receba todo dia" (0 = só guarda aqui)
    brevo_lista_diario: int
    # Hora (Brasília) a partir da qual o horóscopo por email é enviado
    hora_envio_diario: int
    brevo_atributo_whatsapp: str
    # Notificações push: contato que vai nas chaves VAPID e hora (Brasília) do horóscopo por push
    vapid_contato: str
    hora_push_diario: int
    # Limite de mapas grátis por hora no serviço todo (proteção contra abuso)
    limite_gratis_hora: int
    # Segredo compartilhado com o plugin do WordPress (assinatura dos pedidos)
    segredo_webhook: str
    # Pastas
    pasta_dados: Path
    pasta_textos: Path
    pasta_marca: Path
    # Endereço público deste serviço (usado nos links das imagens dos emails)
    url_publica: str
    # Sites que podem chamar a busca de cidades pelo navegador
    origens_permitidas: tuple[str, ...]

    @classmethod
    def do_ambiente(cls) -> "Config":
        base = Path(__file__).resolve().parent.parent.parent
        return cls(
            geonames_usuario=_texto("GEONAMES_USUARIO"),
            brevo_chave_api=_texto("BREVO_CHAVE_API"),
            email_remetente=_texto("EMAIL_REMETENTE", "contato@guiaastral.shop"),
            nome_remetente=_texto("NOME_REMETENTE", "GuiaAstral"),
            email_admin=_texto("EMAIL_ADMIN"),
            brevo_lista_leads=_inteiro("BREVO_LISTA_LEADS", 0),
            brevo_atributo_nome=_texto("BREVO_ATRIBUTO_NOME", "NOME"),
            brevo_lista_clientes=_inteiro("BREVO_LISTA_CLIENTES", 3),
            brevo_lista_diario=_inteiro("BREVO_LISTA_DIARIO", 0),
            hora_envio_diario=min(_inteiro("HORA_ENVIO_DIARIO", 7), 23),
            brevo_atributo_whatsapp=_texto("BREVO_ATRIBUTO_WHATSAPP", "WHATSAPP"),
            vapid_contato=_texto("VAPID_CONTATO", "mailto:contato@guiaastral.shop"),
            hora_push_diario=min(_inteiro("HORA_PUSH_DIARIO", _inteiro("HORA_ENVIO_DIARIO", 7)), 23),
            limite_gratis_hora=_inteiro("LIMITE_GRATIS_HORA", 300),
            segredo_webhook=_texto("SEGREDO_WEBHOOK"),
            pasta_dados=Path(_texto("PASTA_DADOS", str(base / "dados"))),
            pasta_textos=Path(_texto("PASTA_TEXTOS", str(base / "textos_exemplo"))),
            pasta_marca=Path(_texto("PASTA_MARCA", str(base / "marca"))),
            url_publica=_texto("URL_PUBLICA", "https://servico.guiaastral.shop").rstrip("/"),
            origens_permitidas=tuple(
                o.strip()
                for o in _texto(
                    "ORIGENS_PERMITIDAS", "https://guiaastral.shop,https://www.guiaastral.shop"
                ).split(",")
                if o.strip()
            ),
        )
