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
    cabecalhos: dict[str, str] | None = None,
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
    if cabecalhos:
        corpo["headers"] = cabecalhos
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


def faixa_logo(url_logo: str | None) -> str:
    """Faixa escura (#17103E) com a logo no topo dos emails. Vazia sem URL da logo."""
    if not url_logo:
        return ""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        'style="background:#17103E;border-radius:8px;margin:0 0 18px;">'
        '<tr><td align="center" bgcolor="#17103E" style="padding:22px 16px;">'
        f'<img src="{escape(url_logo, quote=True)}" alt="GuiaAstral" width="306" '
        'style="width:306px;max-width:90%;height:auto;border:0;display:block;margin:0 auto;">'
        "</td></tr></table>"
    )


def html_email_cliente(destinatario: str, nome_mapa: str, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome_mapa.strip().lower():
        frase = "Seu <strong>Mapa Astral</strong> está pronto e segue em anexo, em PDF."
    else:
        frase = f"O <strong>Mapa Astral de {escape(nome_mapa)}</strong> está pronto e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Leia com calma, de preferência num momento tranquilo. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_sinastria(destinatario: str, casal: str, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>A <strong>Sinastria de {escape(casal)}</strong> está pronta e segue em anexo, em PDF.</p>
  <p>Uma dica: leiam juntos, com calma. A sinastria mostra onde a relação flui com facilidade
  e onde pede mais cuidado, e conversar sobre isso costuma aproximar. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_revolucao(destinatario: str, nome: str, ano: int, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome.strip().lower():
        frase = f"Sua <strong>Revolução Solar {ano}</strong> está pronta e segue em anexo, em PDF."
    else:
        frase = f"A <strong>Revolução Solar {ano} de {escape(nome)}</strong> está pronta e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Uma dica: leia com calma perto do aniversário e guarde o arquivo. Vale voltar a ele
  ao longo do ano, principalmente nos momentos de decisão. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_previsoes(destinatario: str, nome: str, ano: int, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome.strip().lower():
        frase = f"Suas <strong>Previsões {ano}</strong> estão prontas e seguem em anexo, em PDF."
    else:
        frase = f"As <strong>Previsões {ano} de {escape(nome)}</strong> estão prontas e seguem em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Uma dica: leia a visão geral agora e guarde o arquivo. No começo de cada mês, abra a
  página daquele mês para ver o que está em movimento no seu céu. Se tiver qualquer dúvida
  ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_dinheiro(destinatario: str, nome: str, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome.strip().lower():
        frase = "Seu <strong>Mapa do Dinheiro</strong> está pronto e segue em anexo, em PDF."
    else:
        frase = f"O <strong>Mapa do Dinheiro de {escape(nome)}</strong> está pronto e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Uma dica: comece pelo seu perfil e pelos caminhos de prosperidade, e depois leia o resto
  com calma. Vale reler quando estiver pensando em mudar de trabalho ou organizar as finanças.
  Se tiver qualquer dúvida ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_sexualidade(destinatario: str, nome: str, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome.strip().lower():
        frase = "Seu <strong>Mapa da Sexualidade</strong> está pronto e segue em anexo, em PDF."
    else:
        frase = f"O <strong>Mapa da Sexualidade de {escape(nome)}</strong> está pronto e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase}</p>
  <p>Uma dica: escolha um momento tranquilo, só seu, e comece pelo seu perfil e pelos ingredientes
  da sua intimidade. O conteúdo é para maiores de 18 anos e fala de afeto e desejo de um jeito
  simbólico e respeitoso. Se tiver qualquer dúvida ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""


def html_email_tarot(destinatario: str, nome: str, url_logo: str | None = None) -> str:
    primeiro_nome = escape(destinatario.split()[0]) if destinatario.split() else ""
    if destinatario.strip().lower() == nome.strip().lower():
        frase = "A sua <strong>Tiragem de Tarot</strong> está pronta e segue em anexo, em PDF."
    else:
        frase = f"A <strong>Tiragem de Tarot de {escape(nome)}</strong> está pronta e segue em anexo, em PDF."
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {faixa_logo(url_logo)}
  <p>Olá, {primeiro_nome}!</p>
  <p>{frase} São cinco cartas sorteadas só para você, cada uma com o seu significado para o tema que você escolheu.</p>
  <p>Uma dica: leia com calma, uma carta de cada vez, e anote o que ressoa com o seu momento.
  O Tarot é uma ferramenta de reflexão e autoconhecimento, não uma previsão certa do futuro.
  Se tiver qualquer dúvida ou problema com o arquivo, é só responder a este email.</p>
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">guiaastral.shop</p>
</div>"""
