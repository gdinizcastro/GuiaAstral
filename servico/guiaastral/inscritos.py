"""Receba todo dia: inscritos, link de cancelar e envio diário do horóscopo por email.

Os inscritos ficam num banco SQLite próprio (inscritos.sqlite3). O envio usa a API
transacional da Brevo, um email por pessoa, com o horóscopo do signo escolhido.
Todo email leva o link de cancelar (assinado, sem login) e o cabeçalho List-Unsubscribe.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import sqlite3
import threading
import time
from datetime import date, datetime, timezone
from html import escape
from zoneinfo import ZoneInfo

from .config import Config
from .diario import CacheDiario, hoje
from .email_brevo import ErroEmail, enviar_email, faixa_logo
from .listas import adicionar_contato, remover_contato
from .promo import carregar as carregar_promos
from .promo import escolher as escolher_promo
from .promo import html_promo

log = logging.getLogger("guiaastral.inscritos")

FUSO = "America/Sao_Paulo"
SITE = "https://guiaastral.shop"


def token_cancelar(segredo: str, email: str) -> str:
    return hmac.new(segredo.encode(), b"cancelar:" + email.strip().lower().encode(), hashlib.sha256).hexdigest()[:32]


def token_valido(segredo: str, email: str, token: str) -> bool:
    return bool(segredo) and hmac.compare_digest(token_cancelar(segredo, email), token or "")


def url_cancelar(config: Config, email: str) -> str:
    from urllib.parse import quote

    t = token_cancelar(config.segredo_webhook, email)
    return f"{config.url_publica}/diario/cancelar?e={quote(email.strip().lower())}&t={t}"


class Inscritos:
    def __init__(self, config: Config):
        self.config = config
        config.pasta_dados.mkdir(parents=True, exist_ok=True)
        self._banco = config.pasta_dados / "inscritos.sqlite3"
        self._trava = threading.Lock()
        with self._conectar() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS inscritos (
                    email TEXT PRIMARY KEY,
                    nome TEXT NOT NULL,
                    signo TEXT NOT NULL,
                    ativo INTEGER NOT NULL DEFAULT 1,
                    criado_em TEXT NOT NULL,
                    cancelado_em TEXT,
                    ultimo_envio TEXT
                )"""
            )

    def _conectar(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._banco, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def inscrever(self, email: str, nome: str, signo: str) -> bool:
        """Devolve True se é uma inscrição nova (ou reativação)."""
        email = email.strip().lower()
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._trava, self._conectar() as db:
            linha = db.execute("SELECT ativo FROM inscritos WHERE email = ?", (email,)).fetchone()
            if linha and linha["ativo"]:
                db.execute("UPDATE inscritos SET nome = ?, signo = ? WHERE email = ?", (nome, signo, email))
                return False
            if linha:
                db.execute(
                    "UPDATE inscritos SET nome = ?, signo = ?, ativo = 1, cancelado_em = NULL, ultimo_envio = NULL WHERE email = ?",
                    (nome, signo, email),
                )
            else:
                db.execute(
                    "INSERT INTO inscritos (email, nome, signo, criado_em) VALUES (?, ?, ?, ?)",
                    (email, nome, signo, agora),
                )
        return True

    def cancelar(self, email: str) -> bool:
        email = email.strip().lower()
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._trava, self._conectar() as db:
            r = db.execute(
                "UPDATE inscritos SET ativo = 0, cancelado_em = ? WHERE email = ? AND ativo = 1", (agora, email)
            )
            return r.rowcount > 0

    def pendentes(self, dia: date) -> list[sqlite3.Row]:
        with self._conectar() as db:
            return db.execute(
                "SELECT * FROM inscritos WHERE ativo = 1 AND (ultimo_envio IS NULL OR ultimo_envio < ?)",
                (dia.isoformat(),),
            ).fetchall()

    def marcar_enviado(self, email: str, dia: date) -> None:
        with self._trava, self._conectar() as db:
            db.execute("UPDATE inscritos SET ultimo_envio = ? WHERE email = ?", (dia.isoformat(), email))

    def total_ativos(self) -> int:
        with self._conectar() as db:
            return db.execute("SELECT COUNT(*) FROM inscritos WHERE ativo = 1").fetchone()[0]


# ---------- Email ----------

def _paragrafo(titulo: str, texto: str) -> str:
    if not texto:
        return ""
    return (
        f'<p style="margin:0 0 4px;font-size:12px;letter-spacing:1px;text-transform:uppercase;color:#8a6d2f;">{escape(titulo)}</p>'
        f'<p style="margin:0 0 16px;">{escape(texto)}</p>'
    )


def assunto_diario(dia_info: dict, signo: dict) -> str:
    return f"{signo['simbolo']} {signo['nome']}: seu horóscopo de hoje, {dia_info['data_extenso']}"


def html_diario(
    dia_info: dict,
    signo: dict,
    nome: str,
    url_cancelar_: str,
    url_logo: str | None,
    boas_vindas: bool = False,
    promo: dict | None = None,
    dia: date | None = None,
) -> str:
    primeiro = escape(nome.split()[0]) if nome.split() else ""
    intro = (
        "<p>Pronto! A partir de agora você recebe o horóscopo do seu signo todo dia de manhã. "
        "Para você já começar, o de hoje:</p>"
        if boas_vindas
        else ""
    )
    destaques = "".join(f"<p style=\"margin:0 0 16px;\"><em>{escape(d)}</em></p>" for d in signo.get("destaques", []))
    lua = dia_info["lua"]
    reflexao = dia_info.get("reflexao") or ""
    pagina = f"{SITE}/horoscopo/{signo['chave']}/"
    return f"""\
<div style="font-family: Arial, sans-serif; font-size: 15px; color: #2a2a33; max-width: 560px; line-height: 1.55;">
  {faixa_logo(url_logo)}
  <p>Bom dia, {primeiro}!</p>
  {intro}
  <h2 style="margin:18px 0 2px;font-size:22px;color:#17103E;">{escape(signo['simbolo'])} {escape(signo['nome'])}</h2>
  <p style="margin:0 0 16px;color:#777;font-size:13px;">{escape(dia_info['data_extenso'])}</p>
  {_paragrafo("Geral", signo.get("geral", ""))}
  {_paragrafo("Amor", signo.get("amor", ""))}
  {_paragrafo("Trabalho", signo.get("trabalho", ""))}
  {_paragrafo("Conselho do dia", signo.get("conselho", ""))}
  {destaques}
  <p style="margin:0 0 16px;padding:12px 14px;background:#F3ECE0;border-radius:8px;font-size:14px;">
    <strong>Número da sorte:</strong> {signo.get("numero_sorte", "")} &nbsp;·&nbsp;
    <strong>Cor:</strong> {escape(signo.get("cor", ""))}<br>
    <strong>Lua:</strong> {escape(lua["fase"])} em {escape(lua["signo"])}
  </p>
  {f'<p style="font-style:italic;color:#555;">“{escape(reflexao)}”</p>' if reflexao else ""}
  <p><a href="{pagina}" style="color:#17103E;font-weight:bold;">Ver o horóscopo completo no site</a></p>
{html_promo(promo, dia or date.today())}
  <p>Com carinho,<br>Equipe GuiaAstral</p>
  <hr style="border:0;border-top:1px solid #e5e0d6;margin:22px 0 12px;">
  <p style="font-size:12px;color:#888;">Você recebe este email porque se inscreveu no “Receba todo dia” em guiaastral.shop.
  <a href="{escape(url_cancelar_, quote=True)}" style="color:#888;">Cancelar o envio</a> a qualquer momento, com um clique.</p>
</div>"""


def _signo_do_dia(dia_info: dict, chave: str) -> dict | None:
    return next((s for s in dia_info["signos"] if s["chave"] == chave), None)


def _enviar_um(config: Config, diario: CacheDiario, dia: date, email: str, nome: str, chave: str, boas_vindas=False) -> None:
    info = diario.obter(dia)
    signo = _signo_do_dia(info, chave)
    if not signo:
        raise ErroEmail(f"signo desconhecido: {chave}")
    link = url_cancelar(config, email)
    indice = [s["chave"] for s in info["signos"]].index(chave)
    promo = escolher_promo(carregar_promos(config.pasta_dados), dia, indice)
    enviar_email(
        config.brevo_chave_api,
        (config.nome_remetente, config.email_remetente),
        (nome or email, email),
        ("Bem-vindo(a)! " if boas_vindas else "") + assunto_diario(info, signo),
        html_diario(info, signo, nome, link, f"{config.url_publica}/marca/logo.png", boas_vindas, promo, dia),
        cabecalhos={"List-Unsubscribe": f"<{link}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"},
    )


# ---------- Ações ----------

def enviar_teste(config: Config, diario: CacheDiario, email: str, nome: str, chave: str) -> None:
    """Manda o email do horóscopo uma vez, sem inscrever ninguém (para o dono ver como fica)."""
    _enviar_um(config, diario, hoje(), email, nome, chave, boas_vindas=True)


def inscrever_e_dar_boas_vindas(config: Config, inscritos: Inscritos, diario: CacheDiario, email: str, nome: str, chave: str) -> None:
    """Tarefa de fundo da inscrição: email de boas-vindas (já com o horóscopo de hoje) e lista da Brevo."""
    dia = hoje()
    try:
        _enviar_um(config, diario, dia, email, nome, chave, boas_vindas=True)
        inscritos.marcar_enviado(email, dia)
    except Exception as e:  # noqa: BLE001 - o envio das 7h tenta de novo
        log.warning("boas-vindas do diário falhou para %s: %r", email, e)
    adicionar_contato(config, config.brevo_lista_diario, email, nome)


def cancelar_inscricao(config: Config, inscritos: Inscritos, email: str) -> bool:
    feito = inscritos.cancelar(email)
    if feito:
        remover_contato(config, config.brevo_lista_diario, email)
    return feito


def enviar_diario(config: Config, inscritos: Inscritos, diario: CacheDiario, dia: date | None = None) -> tuple[int, int]:
    """Envia o horóscopo do dia a quem ainda não recebeu. Devolve (enviados, falhas)."""
    dia = dia or hoje()
    enviados = falhas = 0
    for p in inscritos.pendentes(dia):
        try:
            _enviar_um(config, diario, dia, p["email"], p["nome"], p["signo"])
            inscritos.marcar_enviado(p["email"], dia)
            enviados += 1
        except Exception as e:  # noqa: BLE001
            falhas += 1
            log.warning("horóscopo diário falhou para %s: %r", p["email"], e)
        time.sleep(0.2)
    if enviados or falhas:
        log.info("horóscopo diário %s: %d enviados, %d falhas", dia, enviados, falhas)
    return enviados, falhas


class Agendador:
    """Thread que, a partir das 7h de Brasília, envia o horóscopo a quem ainda não recebeu hoje."""

    def __init__(self, config: Config, inscritos: Inscritos, diario: CacheDiario):
        self.config, self.inscritos, self.diario = config, inscritos, diario
        self._parar = threading.Event()
        self._thread = threading.Thread(target=self._rodar, name="diario-agendador", daemon=True)
        self._ultima_falha_dia: date | None = None

    def iniciar(self) -> None:
        self._thread.start()

    def parar(self) -> None:
        self._parar.set()

    def _rodar(self) -> None:
        while not self._parar.wait(60):
            agora = datetime.now(ZoneInfo(FUSO))
            if agora.hour < self.config.hora_envio_diario or not self.config.brevo_chave_api:
                continue
            try:
                if self.inscritos.pendentes(agora.date()):
                    enviar_diario(self.config, self.inscritos, self.diario, agora.date())
            except Exception:  # noqa: BLE001
                log.exception("agendador do diário falhou")


def pagina_cancelamento(titulo: str, texto: str) -> str:
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{escape(titulo)} - GuiaAstral</title></head>
<body style="font-family:Arial,sans-serif;background:#F3ECE0;color:#2a2a33;margin:0;padding:40px 16px;">
<div style="max-width:480px;margin:0 auto;background:#fff;border-radius:12px;padding:28px;text-align:center;">
<h1 style="font-size:22px;color:#17103E;margin-top:0;">{escape(titulo)}</h1>
<p style="line-height:1.5;">{escape(texto)}</p>
<p><a href="{SITE}" style="color:#17103E;font-weight:bold;">Voltar ao GuiaAstral</a></p></div></body></html>"""
