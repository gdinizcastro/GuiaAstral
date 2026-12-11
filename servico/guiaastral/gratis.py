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
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timezone
from html import escape

import httpx
import resvg_py

from .calculo import Mapa
from .config import Config
from .email_brevo import ErroEmail, enviar_email
from .pdf import resolver_variaveis_css
from .textos import Textos

log = logging.getLogger("guiaastral.gratis")

URL_CONTATOS_BREVO = "https://api.brevo.com/v3/contacts"
DIAS_IMAGENS = 30  # a imagem da roda usada no email fica no servidor por 30 dias


# ---------- Imagens para o email ----------
# Muitos programas de email (Gmail, Outlook) não mostram SVG nem imagens embutidas no
# texto. Por isso a roda vira PNG e fica no servidor, num endereço difícil de adivinhar.

def roda_png(resumo: dict, largura: int = 640) -> bytes:
    svg = base64.b64decode(resumo["roda"].split(",", 1)[1]).decode("utf-8")
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, width=largura, background="white"))


def pasta_imagens(config: Config):
    return config.pasta_dados / "imagens"


def salvar_imagem(config: Config, png: bytes) -> str:
    """Guarda o PNG e devolve o nome do arquivo (aleatório)."""
    pasta = pasta_imagens(config)
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"{secrets.token_urlsafe(18)}.png"
    (pasta / nome).write_bytes(png)
    return nome


def limpar_imagens_antigas(config: Config) -> int:
    pasta = pasta_imagens(config)
    if not pasta.is_dir():
        return 0
    limite = time.time() - DIAS_IMAGENS * 86400
    apagadas = 0
    for arquivo in pasta.glob("*.png"):
        if arquivo.stat().st_mtime < limite:
            arquivo.unlink(missing_ok=True)
            apagadas += 1
    return apagadas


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


def _corpo_contato(config: Config, lead: dict, atributos: dict | None = None) -> dict:
    corpo: dict = {"listIds": [config.brevo_lista_leads], "updateEnabled": True}
    if lead.get("email"):
        corpo["email"] = lead["email"]
    else:
        # Só WhatsApp: a Brevo precisa de um identificador, então usamos o número.
        corpo["ext_id"] = f"whatsapp-{lead['whatsapp']}"
    if atributos:
        corpo["attributes"] = atributos
    return corpo


def tentativas_de_atributos(config: Config, lead: dict) -> list[dict]:
    """Combinações de atributos, da mais completa à vazia.

    A Brevo recusa o contato inteiro (erro 400) se um atributo não existe na conta ou se
    o telefone é recusado. Assim, se NOME ou WHATSAPP falhar, ainda tentamos FIRSTNAME e
    SMS (atributos padrão da Brevo) antes de salvar o contato só com o email.
    """
    nomes = [a for a in dict.fromkeys([config.brevo_atributo_nome, "FIRSTNAME"]) if a]
    telefones = [a for a in dict.fromkeys([config.brevo_atributo_whatsapp, "SMS"]) if a]
    primeiro_nome = (lead.get("nome") or "").split()[0] if (lead.get("nome") or "").split() else ""
    numero = "+" + lead["whatsapp"] if lead.get("whatsapp") else ""
    opcoes_nome = [{n: primeiro_nome} for n in nomes] if primeiro_nome else []
    opcoes_tel = [{t: numero} for t in telefones] if numero else []
    tentativas: list[dict] = []
    for tel in opcoes_tel or [{}]:
        for nome in opcoes_nome + [{}]:
            tentativas.append({**nome, **tel})
    for nome in opcoes_nome:
        tentativas.append(nome)
    tentativas.append({})
    unicas = []
    for t in tentativas:
        if t not in unicas:
            unicas.append(t)
    return unicas


ATRIBUTO_TELEFONE = "TELEFONE"
_telefone_pronto = threading.Event()


def garantir_atributo_telefone(config: Config, cabecalhos: dict) -> bool:
    """Cria (uma vez) o atributo de texto TELEFONE na Brevo.

    WHATSAPP e SMS são identificadores únicos na Brevo: se o mesmo número já estiver em
    outro contato (por exemplo, um teste anterior com outro email), ela recusa. Um atributo
    de texto comum aceita qualquer número, repetido ou não.
    """
    if _telefone_pronto.is_set():
        return True
    try:
        r = httpx.post(
            f"{URL_CONTATOS_BREVO}/attributes/normal/{ATRIBUTO_TELEFONE}",
            json={"type": "text"},
            headers=cabecalhos,
            timeout=20,
        )
    except httpx.HTTPError as e:
        log.warning("Brevo (criar atributo TELEFONE) sem resposta: %r", e)
        return False
    # 201 = criado; 400 com "already exists" = já existia
    if r.status_code < 300 or "exist" in r.text.lower():
        _telefone_pronto.set()
        return True
    log.warning("Brevo não criou o atributo TELEFONE (%s): %s", r.status_code, r.text[:300])
    return False


def enviar_lead_brevo(config: Config, lead: dict) -> bool:
    """Coloca o contato na lista da Brevo. Devolve True se deu certo."""
    if not (config.brevo_chave_api and config.brevo_lista_leads):
        return False
    cabecalhos = {"api-key": config.brevo_chave_api, "accept": "application/json"}
    tentativas = tentativas_de_atributos(config, lead)
    if lead.get("whatsapp") and garantir_atributo_telefone(config, cabecalhos):
        numero = "+" + lead["whatsapp"]
        com_telefone = [{**t, ATRIBUTO_TELEFONE: numero} for t in tentativas]
        tentativas = com_telefone + tentativas
        # sem repetir combinações
        unicas: list[dict] = []
        for t in tentativas:
            if t not in unicas:
                unicas.append(t)
        tentativas = unicas
    for atributos in tentativas:
        corpo = _corpo_contato(config, lead, atributos)
        try:
            r = httpx.post(URL_CONTATOS_BREVO, json=corpo, headers=cabecalhos, timeout=20)
        except httpx.HTTPError as e:
            log.warning("Brevo (contato) sem resposta: %r", e)
            return False
        if r.status_code < 300:
            if lead.get("whatsapp") and not any(v.startswith("+") for v in atributos.values()):
                log.warning("Brevo: contato salvo SEM o telefone (todas as tentativas com telefone falharam)")
            return True
        log.warning("Brevo recusou o contato com atributos %s (%s): %s", list(atributos), r.status_code, r.text[:300])
        if r.status_code != 400:
            return False
    return False


def html_email_resumo(
    resumo: dict, url_oferta: str | None, url_roda: str | None = None, url_logo: str | None = None
) -> str:
    primeiro_nome = escape(resumo["nome"].split()[0]) if resumo["nome"].split() else ""
    logo = ""
    if url_logo:
        logo = (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            'style="background:#17103E;border-radius:8px;margin:0 0 18px;">'
            '<tr><td align="center" bgcolor="#17103E" style="padding:22px 16px;">'
            f'<img src="{escape(url_logo, quote=True)}" alt="GuiaAstral" width="306" '
            'style="width:306px;max-width:90%;height:auto;border:0;display:block;margin:0 auto;">'
            "</td></tr></table>"
        )
    roda = ""
    if url_roda:
        roda = (
            f'<p style="text-align:center;margin:18px 0;"><img src="{escape(url_roda, quote=True)}" '
            'alt="A roda do seu mapa astral" width="480" style="width:480px;max-width:100%;height:auto;border:0;"></p>'
        )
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
            '<p style="margin:24px 0;text-align:center;">'
            f'<a href="{escape(url_oferta, quote=True)}" style="background:#3b2a6b;color:#fff;'
            'padding:12px 20px;border-radius:6px;text-decoration:none;display:inline-block;">'
            "Quero o Mapa Astral Completo</a></p>"
        )
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.5;">
  {logo}
  <p>Olá, {primeiro_nome}!</p>
  <p>Aqui está o resumo do seu mapa astral ({escape(resumo["nascimento"])}).</p>
  {roda}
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
        base = config.url_publica
        url_roda = url_logo = None
        if base:
            try:
                limpar_imagens_antigas(config)
                url_roda = f"{base}/imagens/{salvar_imagem(config, roda_png(resumo))}"
            except (OSError, ValueError):
                log.exception("não consegui gerar a imagem da roda para o email")
            if (config.pasta_marca / "logo.png").is_file():
                url_logo = f"{base}/marca/logo.png"
        try:
            enviar_email(
                config.brevo_chave_api,
                (config.nome_remetente, config.email_remetente),
                (lead.get("nome") or "", lead["email"]),
                "Seu mapa astral grátis ✨",
                html_email_resumo(resumo, url_oferta, url_roda, url_logo),
            )
        except ErroEmail as e:
            log.warning("email do mapa grátis não foi enviado: %s", e)
        except httpx.HTTPError as e:
            log.warning("email do mapa grátis sem resposta da Brevo: %r", e)
