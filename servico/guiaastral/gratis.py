"""Mapa grátis: resumo curto (Sol, Lua e Ascendente) e registro do contato (lead).

O WordPress chama POST /gratis (assinado). O serviço calcula o mapa, devolve o resumo
para a página mostrar na hora e, em segundo plano:
  1. guarda o contato em PASTA_DADOS/leads.jsonl (cópia de segurança);
  2. coloca o contato na lista da Brevo (BREVO_LISTA_LEADS), se configurada;
  3. manda o resumo por email, se a pessoa informou um email.
"""

from __future__ import annotations

import base64
import json
import logging
import threading
import time
from collections import deque
from datetime import datetime, timezone
from html import escape

import httpx

from .calculo import Mapa
from .config import Config
from .email_brevo import ErroEmail, enviar_email
from .pdf import resolver_variaveis_css
from .textos import Textos

log = logging.getLogger("guiaastral.gratis")

URL_CONTATOS_BREVO = "https://api.brevo.com/v3/contacts"


# ---------- Resumo ----------

def resumo_gratis(mapa: Mapa, textos: Textos) -> dict:
    """Dados do resumo grátis, prontos para virar JSON."""
    d = mapa.dados
    sol, lua = mapa.planeta("sun"), mapa.planeta("moon")
    itens = [
        {
            "titulo": f"Sol em {sol.signo}",
            "simbolo": sol.signo_simbolo,
            "subtitulo": "Sua essência",
            "texto": textos.resumo(f"planeta-signo/sol-{sol.signo_chave}") or "",
        },
        {
            "titulo": f"Lua em {lua.signo}",
            "simbolo": lua.signo_simbolo,
            "subtitulo": "Suas emoções",
            "texto": textos.resumo(f"planeta-signo/lua-{lua.signo_chave}") or "",
        },
    ]
    if mapa.ascendente:
        asc = mapa.ascendente
        itens.append(
            {
                "titulo": f"Ascendente em {asc.signo}",
                "simbolo": asc.signo_simbolo,
                "subtitulo": "Como você se mostra ao mundo",
                "texto": textos.resumo(f"ascendente/{asc.signo_chave}") or "",
            }
        )
    avisos = []
    if mapa.lua_alternativa:
        avisos.append(
            f"No dia do seu nascimento a Lua mudou de signo, e sem a hora não dá para ter certeza: "
            f"ela pode estar em {lua.signo} ou em {mapa.lua_alternativa[0]}. "
            "O Mapa Astral Completo explica os dois."
        )
    if not d.hora_conhecida:
        avisos.append(
            "Sem a hora de nascimento não é possível calcular o Ascendente. "
            "Se puder, confira a certidão de nascimento e refaça o mapa."
        )
    elemento = max(mapa.elementos, key=mapa.elementos.get)
    roda = resolver_variaveis_css(mapa.roda_svg).encode("utf-8")
    cidade = d.cidade.descricao
    return {
        "nome": d.nome,
        "nascimento": f"{d.data_extenso}, {d.hora_extenso}" + (f", em {cidade}" if cidade else ""),
        "itens": itens,
        "elemento_dominante": {"nome": elemento, "porcentagem": mapa.elementos[elemento]},
        "avisos": avisos,
        "roda": "data:image/svg+xml;base64," + base64.b64encode(roda).decode(),
    }


# ---------- Limite de uso ----------

class Limite:
    """Conta quantos mapas grátis foram feitos na última hora (no serviço todo)."""

    def __init__(self, por_hora: int):
        self.por_hora = por_hora
        self._horarios: deque[float] = deque()
        self._trava = threading.Lock()

    def permitir(self) -> bool:
        agora = time.monotonic()
        with self._trava:
            while self._horarios and agora - self._horarios[0] > 3600:
                self._horarios.popleft()
            if len(self._horarios) >= self.por_hora:
                return False
            self._horarios.append(agora)
            return True


# ---------- Contato (lead) ----------

def guardar_lead(config: Config, lead: dict) -> None:
    """Cópia de segurança do contato, uma linha JSON por pessoa."""
    config.pasta_dados.mkdir(parents=True, exist_ok=True)
    linha = json.dumps({"em": datetime.now(timezone.utc).isoformat(timespec="seconds"), **lead}, ensure_ascii=False)
    with open(config.pasta_dados / "leads.jsonl", "a", encoding="utf-8") as arquivo:
        arquivo.write(linha + "\n")


def _corpo_contato(config: Config, lead: dict, com_atributos: bool) -> dict:
    corpo: dict = {"listIds": [config.brevo_lista_leads], "updateEnabled": True}
    if lead.get("email"):
        corpo["email"] = lead["email"]
    else:
        # Só WhatsApp: a Brevo precisa de um identificador, então usamos o número.
        corpo["ext_id"] = f"whatsapp-{lead['whatsapp']}"
    if com_atributos:
        atributos = {}
        if lead.get("nome") and config.brevo_atributo_nome:
            atributos[config.brevo_atributo_nome] = lead["nome"].split()[0]
        if lead.get("whatsapp") and config.brevo_atributo_whatsapp:
            atributos[config.brevo_atributo_whatsapp] = "+" + lead["whatsapp"]
        if atributos:
            corpo["attributes"] = atributos
    return corpo


def enviar_lead_brevo(config: Config, lead: dict) -> bool:
    """Coloca o contato na lista da Brevo. Devolve True se deu certo."""
    if not (config.brevo_chave_api and config.brevo_lista_leads):
        return False
    cabecalhos = {"api-key": config.brevo_chave_api, "accept": "application/json"}
    for com_atributos in (True, False):
        corpo = _corpo_contato(config, lead, com_atributos)
        try:
            r = httpx.post(URL_CONTATOS_BREVO, json=corpo, headers=cabecalhos, timeout=20)
        except httpx.HTTPError as e:
            log.warning("Brevo (contato) sem resposta: %r", e)
            return False
        if r.status_code < 300:
            return True
        log.warning("Brevo recusou o contato (%s): %s", r.status_code, r.text[:300])
        if r.status_code != 400 or "attributes" not in corpo:
            return False
        # Talvez o atributo (NOME, WHATSAPP...) não exista na conta: tenta sem atributos.
    return False


def html_email_resumo(resumo: dict, url_oferta: str | None) -> str:
    primeiro_nome = escape(resumo["nome"].split()[0]) if resumo["nome"].split() else ""
    blocos = "".join(
        f'<h3 style="margin:18px 0 4px;color:#3b2a6b;">{escape(i["simbolo"])} {escape(i["titulo"])}</h3>'
        f'<p style="margin:0 0 4px;font-size:13px;color:#8a6d2f;">{escape(i["subtitulo"])}</p>'
        f'<p style="margin:0;">{escape(i["texto"])}</p>'
        for i in resumo["itens"]
    )
    avisos = "".join(f'<p style="font-size:13px;color:#666;">{escape(a)}</p>' for a in resumo["avisos"])
    botao = ""
    if url_oferta:
        botao = (
            '<p style="margin:24px 0;">'
            f'<a href="{escape(url_oferta, quote=True)}" style="background:#3b2a6b;color:#fff;'
            'padding:12px 20px;border-radius:6px;text-decoration:none;display:inline-block;">'
            "Quero o Mapa Astral Completo</a></p>"
        )
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  <p>Olá, {primeiro_nome}!</p>
  <p>Aqui está o resumo do seu mapa astral ({escape(resumo["nascimento"])}).</p>
  {blocos}
  {avisos}
  <p style="margin-top:22px;">Isso é só o começo. O <strong>Mapa Astral Completo</strong> traz a roda do seu céu,
  todos os planetas, as casas, os aspectos e o que cada um diz sobre você, num PDF para ler com calma.</p>
  {botao}
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <p style="font-size: 12px; color: #888;">Você recebeu este email porque pediu um mapa grátis em guiaastral.shop.
  Para não receber mais nossos emails, responda com "sair".</p>
</div>"""


def processar_lead(config: Config, lead: dict, resumo: dict, url_oferta: str | None) -> None:
    """Roda em segundo plano depois de responder ao WordPress."""
    try:
        guardar_lead(config, lead)
    except OSError:
        log.exception("não consegui guardar o lead em leads.jsonl")
    enviar_lead_brevo(config, lead)
    if lead.get("email") and config.brevo_chave_api:
        try:
            enviar_email(
                config.brevo_chave_api,
                (config.nome_remetente, config.email_remetente),
                (lead.get("nome") or "", lead["email"]),
                "Seu mapa astral grátis ✨",
                html_email_resumo(resumo, url_oferta),
            )
        except ErroEmail as e:
            log.warning("email do mapa grátis não foi enviado: %s", e)
        except httpx.HTTPError as e:
            log.warning("email do mapa grátis sem resposta da Brevo: %r", e)
