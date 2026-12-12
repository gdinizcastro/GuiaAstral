"""Notificações push do app e do site (Web Push com chaves VAPID, sem serviço pago).

Como funciona:
  - Na primeira vez, o serviço cria um par de chaves VAPID e guarda a privada em
    <PASTA_DADOS>/vapid-privada.pem (nunca sai do servidor). A pública vai para o site
    (GET /push/chave) e o navegador usa para criar a "assinatura" de notificações.
  - O WordPress repassa a assinatura (endereço + chaves do aparelho + signo escolhido)
    para POST /push/inscrever. Fica tudo num SQLite próprio (push.sqlite3).
  - Todo dia, a partir de HORA_PUSH_DIARIO (padrão 7h de Brasília), cada aparelho com signo
    recebe o resumo do horóscopo do dia; quem não escolheu signo recebe as energias do dia.
  - Pelo painel do WordPress o dono manda avisos manuais (para todos ou um signo).
  - Endereços que o serviço de push diz que não existem mais (404/410) são apagados.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .config import Config
from .diario import CacheDiario, hoje

log = logging.getLogger("guiaastral.push")

FUSO = "America/Sao_Paulo"
SITE = "https://guiaastral.shop"

# Só mandamos para os serviços de push dos navegadores (evita usar o servidor para chamar
# endereços quaisquer).
HOSTS_PUSH = (
    "fcm.googleapis.com",
    "android.googleapis.com",
    "updates.push.services.mozilla.com",
    "web.push.apple.com",
)
SUFIXOS_PUSH = (".push.services.mozilla.com", ".notify.windows.com", ".push.apple.com")

MAX_FALHAS = 5


def endpoint_permitido(endpoint: str) -> bool:
    try:
        partes = urlsplit(endpoint)
    except ValueError:
        return False
    host = (partes.hostname or "").lower()
    if partes.scheme != "https" or not host:
        return False
    return host in HOSTS_PUSH or any(host.endswith(s) for s in SUFIXOS_PUSH)


def url_do_site(url: str) -> str | None:
    """Aceita só links do próprio site (caminho "/..." ou https://guiaastral.shop/...)."""
    url = (url or "").strip()
    if not url:
        return SITE + "/app/"
    if url.startswith("/") and not url.startswith("//"):
        return SITE + url
    partes = urlsplit(url)
    if partes.scheme == "https" and (partes.hostname or "").lower() in ("guiaastral.shop", "www.guiaastral.shop"):
        return url
    return None


def com_origem_app(url: str, origem: str) -> str:
    """No app, o link leva ?origem=app para o site saber que está dentro do app."""
    if origem != "app" or "origem=app" in url:
        return url
    base, _, ancora = url.partition("#")
    base += ("&" if "?" in base else "?") + "origem=app"
    return base + ("#" + ancora if ancora else "")


# ---------------------------------------------------------------- chaves VAPID


class ChavesVapid:
    """Carrega (ou cria na primeira vez) a chave privada VAPID do servidor."""

    def __init__(self, pasta: Path):
        self.arquivo = pasta / "vapid-privada.pem"
        self._vapid = None
        self._publica = ""
        self._trava = threading.Lock()

    def _carregar(self) -> None:
        if self._vapid is not None:
            return
        from cryptography.hazmat.primitives import serialization
        from py_vapid import Vapid02, b64urlencode

        with self._trava:
            if self._vapid is not None:
                return
            self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            if self.arquivo.exists():
                vapid = Vapid02.from_file(str(self.arquivo))
            else:
                vapid = Vapid02()
                vapid.generate_keys()
                vapid.save_key(str(self.arquivo))
                self.arquivo.chmod(0o600)
                log.info("chaves VAPID criadas em %s", self.arquivo)
            bruto = vapid.public_key.public_bytes(
                serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
            )
            self._publica = b64urlencode(bruto)
            self._vapid = vapid

    @property
    def publica(self) -> str:
        self._carregar()
        return self._publica

    @property
    def vapid(self):
        self._carregar()
        return self._vapid


# ---------------------------------------------------------------- banco


class Assinaturas:
    def __init__(self, config: Config):
        config.pasta_dados.mkdir(parents=True, exist_ok=True)
        self._banco = config.pasta_dados / "push.sqlite3"
        self._trava = threading.Lock()
        with self._conectar() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS assinaturas (
                    endpoint TEXT PRIMARY KEY,
                    p256dh TEXT NOT NULL,
                    auth TEXT NOT NULL,
                    signo TEXT,
                    diario INTEGER NOT NULL DEFAULT 1,
                    origem TEXT NOT NULL DEFAULT 'site',
                    criado_em TEXT NOT NULL,
                    atualizado_em TEXT NOT NULL,
                    ultimo_diario TEXT,
                    falhas INTEGER NOT NULL DEFAULT 0
                )"""
            )
            db.execute(
                """CREATE TABLE IF NOT EXISTS campanhas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    criado_em TEXT NOT NULL,
                    titulo TEXT NOT NULL,
                    texto TEXT NOT NULL,
                    url TEXT NOT NULL,
                    signo TEXT,
                    enviados INTEGER NOT NULL DEFAULT 0,
                    falhas INTEGER NOT NULL DEFAULT 0,
                    removidos INTEGER NOT NULL DEFAULT 0,
                    terminado INTEGER NOT NULL DEFAULT 0
                )"""
            )

    def _conectar(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._banco, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _agora() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def salvar(
        self,
        endpoint: str,
        p256dh: str,
        auth: str,
        signo: str | None,
        diario: bool = True,
        origem: str = "site",
        antigo: str | None = None,
    ) -> bool:
        """Grava (ou atualiza) um aparelho. Devolve True se é novo."""
        agora = self._agora()
        with self._trava, self._conectar() as db:
            if antigo and antigo != endpoint:
                velho = db.execute("SELECT signo, diario, origem FROM assinaturas WHERE endpoint = ?", (antigo,)).fetchone()
                if velho:
                    # O navegador trocou a assinatura sozinho: mantém o que a pessoa escolheu.
                    signo = signo or velho["signo"]
                    origem = velho["origem"] if origem == "site" else origem
                    db.execute("DELETE FROM assinaturas WHERE endpoint = ?", (antigo,))
            existe = db.execute("SELECT 1 FROM assinaturas WHERE endpoint = ?", (endpoint,)).fetchone()
            if existe:
                db.execute(
                    """UPDATE assinaturas SET p256dh = ?, auth = ?, signo = ?, diario = ?, origem = ?,
                       atualizado_em = ?, falhas = 0 WHERE endpoint = ?""",
                    (p256dh, auth, signo, int(diario), origem, agora, endpoint),
                )
                return False
            db.execute(
                """INSERT INTO assinaturas (endpoint, p256dh, auth, signo, diario, origem, criado_em, atualizado_em)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (endpoint, p256dh, auth, signo, int(diario), origem, agora, agora),
            )
            return True

    def remover(self, endpoint: str) -> bool:
        with self._trava, self._conectar() as db:
            return db.execute("DELETE FROM assinaturas WHERE endpoint = ?", (endpoint,)).rowcount > 0

    def obter(self, endpoint: str) -> sqlite3.Row | None:
        with self._conectar() as db:
            return db.execute("SELECT * FROM assinaturas WHERE endpoint = ?", (endpoint,)).fetchone()

    def todas(self, signo: str | None = None) -> list[sqlite3.Row]:
        with self._conectar() as db:
            if signo:
                return db.execute("SELECT * FROM assinaturas WHERE signo = ?", (signo,)).fetchall()
            return db.execute("SELECT * FROM assinaturas").fetchall()

    def pendentes_diario(self, dia: date) -> list[sqlite3.Row]:
        with self._conectar() as db:
            return db.execute(
                "SELECT * FROM assinaturas WHERE diario = 1 AND (ultimo_diario IS NULL OR ultimo_diario < ?)",
                (dia.isoformat(),),
            ).fetchall()

    def marcar_diario(self, endpoint: str, dia: date) -> None:
        with self._trava, self._conectar() as db:
            db.execute("UPDATE assinaturas SET ultimo_diario = ? WHERE endpoint = ?", (dia.isoformat(), endpoint))

    def registrar_resultado(self, endpoint: str, resultado: str) -> None:
        """ok zera as falhas; falha soma uma (e apaga depois de MAX_FALHAS seguidas); removida apaga."""
        with self._trava, self._conectar() as db:
            if resultado == "ok":
                db.execute("UPDATE assinaturas SET falhas = 0 WHERE endpoint = ?", (endpoint,))
            elif resultado == "removida":
                db.execute("DELETE FROM assinaturas WHERE endpoint = ?", (endpoint,))
            else:
                db.execute("UPDATE assinaturas SET falhas = falhas + 1 WHERE endpoint = ?", (endpoint,))
                db.execute("DELETE FROM assinaturas WHERE endpoint = ? AND falhas >= ?", (endpoint, MAX_FALHAS))

    def nova_campanha(self, titulo: str, texto: str, url: str, signo: str | None) -> int:
        with self._trava, self._conectar() as db:
            cur = db.execute(
                "INSERT INTO campanhas (criado_em, titulo, texto, url, signo) VALUES (?, ?, ?, ?, ?)",
                (self._agora(), titulo, texto, url, signo),
            )
            return int(cur.lastrowid)

    def fechar_campanha(self, campanha: int, enviados: int, falhas: int, removidos: int) -> None:
        with self._trava, self._conectar() as db:
            db.execute(
                "UPDATE campanhas SET enviados = ?, falhas = ?, removidos = ?, terminado = 1 WHERE id = ?",
                (enviados, falhas, removidos, campanha),
            )

    def resumo(self) -> dict:
        with self._conectar() as db:
            total = db.execute("SELECT COUNT(*) FROM assinaturas").fetchone()[0]
            app = db.execute("SELECT COUNT(*) FROM assinaturas WHERE origem = 'app'").fetchone()[0]
            diario = db.execute("SELECT COUNT(*) FROM assinaturas WHERE diario = 1").fetchone()[0]
            por_signo = {
                (r[0] or "sem_signo"): r[1]
                for r in db.execute("SELECT signo, COUNT(*) FROM assinaturas GROUP BY signo").fetchall()
            }
            campanhas = [
                dict(r)
                for r in db.execute(
                    "SELECT id, criado_em, titulo, signo, enviados, falhas, removidos, terminado FROM campanhas ORDER BY id DESC LIMIT 10"
                ).fetchall()
            ]
        return {"total": total, "app": app, "diario": diario, "por_signo": por_signo, "campanhas": campanhas}


# ---------------------------------------------------------------- envio


def enviar_um(chaves: ChavesVapid, contato: str, assinatura: sqlite3.Row | dict, dados: dict, ttl: int = 12 * 3600) -> str:
    """Manda uma notificação. Devolve "ok", "removida" (aparelho não existe mais) ou "falha"."""
    from pywebpush import WebPushException, webpush

    if not endpoint_permitido(assinatura["endpoint"]):
        return "removida"
    try:
        webpush(
            subscription_info={
                "endpoint": assinatura["endpoint"],
                "keys": {"p256dh": assinatura["p256dh"], "auth": assinatura["auth"]},
            },
            data=json.dumps(dados, ensure_ascii=False),
            vapid_private_key=chaves.vapid,
            vapid_claims={"sub": contato},
            ttl=ttl,
            timeout=15,
        )
        return "ok"
    except WebPushException as e:
        status = getattr(e.response, "status_code", None)
        if status in (404, 410):
            return "removida"
        log.warning("push falhou (%s): %s", status, str(e)[:200])
        return "falha"
    except Exception as e:  # noqa: BLE001
        log.warning("push falhou: %r", e)
        return "falha"


def _primeira_frase(texto: str, limite: int = 150) -> str:
    texto = (texto or "").strip()
    m = re.match(r"^.+?[.!?](?=\s|$)", texto)
    frase = m.group(0) if m else texto
    if len(frase) > limite:
        frase = frase[: limite - 1].rsplit(" ", 1)[0] + "…"
    return frase


def mensagem_diaria(info: dict, chave_signo: str | None, origem: str) -> dict:
    signo = next((s for s in info["signos"] if s["chave"] == chave_signo), None) if chave_signo else None
    if signo:
        return {
            "titulo": f"{signo['simbolo']} {signo['nome']}: seu horóscopo de hoje",
            "texto": _primeira_frase(signo.get("geral", "")) or "Veja o que o céu reserva para o seu dia.",
            "url": com_origem_app(f"{SITE}/app/?signo={signo['chave']}", origem)
            if origem == "app"
            else f"{SITE}/horoscopo/{signo['chave']}/",
            "tag": "diario",
        }
    lua = info.get("lua", {})
    reflexao = _primeira_frase(info.get("reflexao") or "", 110)
    texto = f"{lua.get('fase', 'Lua')} em {lua.get('signo', '')}."
    if reflexao:
        texto += f" {reflexao}"
    return {
        "titulo": "✨ As energias de hoje",
        "texto": texto.strip(),
        "url": com_origem_app(f"{SITE}/app/", origem),
        "tag": "diario",
    }


def enviar_diario(config: Config, chaves: ChavesVapid, assinaturas: Assinaturas, diario: CacheDiario, dia: date | None = None) -> tuple[int, int]:
    dia = dia or hoje()
    pendentes = assinaturas.pendentes_diario(dia)
    if not pendentes:
        return 0, 0
    info = diario.obter(dia)

    def um(a):
        resultado = enviar_um(chaves, config.vapid_contato, a, mensagem_diaria(info, a["signo"], a["origem"]))
        assinaturas.registrar_resultado(a["endpoint"], resultado)
        if resultado != "removida":
            assinaturas.marcar_diario(a["endpoint"], dia)
        return resultado

    with ThreadPoolExecutor(max_workers=6) as ex:
        resultados = list(ex.map(um, pendentes))
    ok = resultados.count("ok")
    log.info("push diário %s: %d enviados, %d falhas, %d removidos", dia, ok, resultados.count("falha"), resultados.count("removida"))
    return ok, len(resultados) - ok


def enviar_campanha(
    config: Config,
    chaves: ChavesVapid,
    assinaturas: Assinaturas,
    campanha: int,
    titulo: str,
    texto: str,
    url: str,
    alvos: list,
) -> dict:
    def um(a):
        dados = {"titulo": titulo, "texto": texto, "url": com_origem_app(url, a["origem"]), "tag": f"aviso-{campanha}"}
        resultado = enviar_um(chaves, config.vapid_contato, a, dados, ttl=3 * 24 * 3600)
        assinaturas.registrar_resultado(a["endpoint"], resultado)
        return resultado

    with ThreadPoolExecutor(max_workers=6) as ex:
        resultados = list(ex.map(um, alvos))
    contagem = {k: resultados.count(k) for k in ("ok", "falha", "removida")}
    assinaturas.fechar_campanha(campanha, contagem["ok"], contagem["falha"], contagem["removida"])
    log.info("aviso push %d: %s", campanha, contagem)
    return contagem


class AgendadorPush:
    """Thread que, a partir de HORA_PUSH_DIARIO (Brasília), manda o horóscopo do dia por push."""

    def __init__(self, config: Config, chaves: ChavesVapid, assinaturas: Assinaturas, diario: CacheDiario):
        self.config, self.chaves, self.assinaturas, self.diario = config, chaves, assinaturas, diario
        self._parar = threading.Event()
        self._thread = threading.Thread(target=self._rodar, name="push-agendador", daemon=True)

    def iniciar(self) -> None:
        self._thread.start()

    def parar(self) -> None:
        self._parar.set()

    def _rodar(self) -> None:
        while not self._parar.wait(60):
            agora = datetime.now(ZoneInfo(FUSO))
            if agora.hour < self.config.hora_push_diario:
                continue
            try:
                enviar_diario(self.config, self.chaves, self.assinaturas, self.diario, agora.date())
            except Exception:  # noqa: BLE001
                log.exception("agendador do push falhou")
