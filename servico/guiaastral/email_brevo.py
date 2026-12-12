"""Envio de emails pela API transacional da Brevo."""

from __future__ import annotations

import base64
from html import escape

import httpx

URL_BREVO = "https://api.brevo.com/v3/smtp/email"


class ErroEmail(Exception):
    pass


def enviar_email(
    chave_api: str,
    remetente: tuple[str, str],  # (nome, email)
    para: tuple[str, str],  # (nome, email)
    assunto: str,
    html: str,
    anexo: tuple[str, bytes] | None = None,  # (nome do arquivo, conteúdo)
) -> str:
    """Envia o email e devolve o id da mensagem na Brevo."""
    if not chave_api:
        raise ErroEmail("BREVO_CHAVE_API não configurada")
    corpo: dict = {
        "sender": {"name": remetente[0], "email": remetente[1]},
        "to": [{"name": para[0], "email": para[1]}],
        "subject": assunto,
        "htmlContent": html,
    }
    if anexo:
        corpo["attachment"] = [
            {"name": anexo[0], "content": base64.b64encode(anexo[1]).decode()}
        ]
    resposta = httpx.post(
        URL_BREVO,
        json=corpo,
        headers={"api-key": chave_api, "accept": "application/json"},
        timeout=30,
    )
    if resposta.status_code >= 300:
        raise ErroEmail(f"Brevo respondeu {resposta.status_code}: {resposta.text[:300]}")
    return resposta.json().get("messageId", "")


def html_email_cliente(destinatario: str, nome_mapa: str) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome_mapa.strip().lower():
        frase = "Seu <strong>Mapa Astral</strong> está pronto e segue em anexo, em PDF."
    else:
        frase = f"O <strong>Mapa Astral de {escape(nome_mapa)}</strong> está pronto e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px;">
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Leia com calma, de preferência num momento tranquilo. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_sinastria(destinatario: str, casal: str) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px;">
  <p>Olá, {primeiro_nome}!</p>
  <p>A <strong>Sinastria de {escape(casal)}</strong> está pronta e segue em anexo, em PDF.</p>
  <p>Uma dica: leiam juntos, com calma. A sinastria mostra onde a relação flui com facilidade
  e onde pede mais cuidado, e conversar sobre isso costuma aproximar. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""
