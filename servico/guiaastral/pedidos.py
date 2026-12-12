"""Fila de pedidos: guarda cada pedido num banco SQLite e processa um por vez.

Estados: pendente -> processando -> enviado | erro
"""

from __future__ import annotations

import json
import logging
import queue
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .calculo import DadosNascimento, ErroDados, calcular_mapa
from .cidades import Cidade, ErroCidade, cidade_por_id
from .config import Config
from .dinheiro import calcular_dinheiro
from .sexualidade import calcular_sexualidade
from .email_brevo import enviar_email, html_email_tarot, html_email_cliente, html_email_dinheiro, html_email_previsoes, html_email_revolucao, html_email_sexualidade, html_email_sinastria
from .pdf import gerar_pdf, gerar_pdf_tarot, gerar_pdf_dinheiro, gerar_pdf_previsoes, gerar_pdf_revolucao, gerar_pdf_sexualidade, gerar_pdf_sinastria
from .previsoes import calcular_previsoes
from .revolucao import calcular_revolucao
from .sinastria import calcular_sinastria, primeiro_nome
from .tarot import sortear
from .textos import Textos

log = logging.getLogger("guiaastral.pedidos")

MAX_TENTATIVAS = 3
DIAS_RETENCAO = 365  # LGPD: apaga dados e PDFs depois de 12 meses


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Pedido:
    id: str
    estado: str
    dados: dict
    tentativas: int
    erro: str | None
    criado_em: str
    atualizado_em: str


def _cidade(c: dict, geonames_usuario: str) -> Cidade:
    if c.get("geonames_id"):
        return cidade_por_id(int(c["geonames_id"]), geonames_usuario)
    return Cidade(
        geonames_id=0,
        nome=c["nome"],
        estado=c.get("estado", ""),
        pais=c.get("pais", ""),
        lat=float(c["lat"]),
        lng=float(c["lng"]),
        fuso=c["fuso"],
    )


def _pessoa(dados: dict, geonames_usuario: str) -> DadosNascimento:
    nascimento = date.fromisoformat(dados["data_nascimento"])
    hora = minuto = None
    if dados.get("hora_nascimento"):
        h, m = dados["hora_nascimento"].split(":")[:2]
        hora, minuto = int(h), int(m)
    cidade = _cidade(dados["cidade"], geonames_usuario)
    return DadosNascimento(dados["nome"], nascimento, hora, minuto, cidade)


def dados_do_pedido(dados: dict, geonames_usuario: str) -> tuple[DadosNascimento, str]:
    """Converte o JSON recebido do WordPress em DadosNascimento. Devolve (dados, email)."""
    try:
        return _pessoa(dados, geonames_usuario), dados["email"]
    except (KeyError, ValueError, TypeError) as e:
        raise ErroDados(f"Dados do pedido incompletos ou inválidos: {e}") from e


def segunda_pessoa(dados: dict, geonames_usuario: str) -> DadosNascimento:
    """Dados da segunda pessoa de uma sinastria."""
    try:
        return _pessoa(dados["pessoa2"], geonames_usuario)
    except (KeyError, ValueError, TypeError) as e:
        raise ErroDados(f"Dados da segunda pessoa incompletos ou inválidos: {e}") from e


def dados_revolucao(dados: dict, geonames_usuario: str) -> tuple[int, Cidade]:
    """Ano e cidade do aniversário de uma revolução solar."""
    try:
        return int(dados["ano_revolucao"]), _cidade(dados["cidade_revolucao"], geonames_usuario)
    except (KeyError, ValueError, TypeError) as e:
        raise ErroDados(f"Dados da revolução solar incompletos ou inválidos: {e}") from e


def ano_previsoes(dados: dict) -> int:
    """Ano pedido nas previsões do ano."""
    try:
        return int(dados["ano_previsoes"])
    except (KeyError, ValueError, TypeError) as e:
        raise ErroDados(f"Ano das previsões ausente ou inválido: {e}") from e


class Fila:
    def __init__(self, config: Config):
        self.config = config
        self.pasta_pdfs = config.pasta_dados / "pdfs"
        self.pasta_pdfs.mkdir(parents=True, exist_ok=True)
        self._banco = config.pasta_dados / "pedidos.sqlite3"
        self._trava = threading.Lock()
        self._fila: queue.Queue[str] = queue.Queue()
        self._parar = threading.Event()
        with self._conectar() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS pedidos (
                    id TEXT PRIMARY KEY,
                    estado TEXT NOT NULL,
                    dados TEXT NOT NULL,
                    tentativas INTEGER NOT NULL DEFAULT 0,
                    erro TEXT,
                    criado_em TEXT NOT NULL,
                    atualizado_em TEXT NOT NULL
                )"""
            )

    # ---------- banco ----------
    def _conectar(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._banco, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def obter(self, pedido_id: str) -> Pedido | None:
        with self._conectar() as db:
            linha = db.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if not linha:
            return None
        return Pedido(**{**dict(linha), "dados": json.loads(linha["dados"])})

    def _atualizar(self, pedido_id: str, **campos) -> None:
        campos["atualizado_em"] = _agora()
        sets = ", ".join(f"{k} = ?" for k in campos)
        with self._trava, self._conectar() as db:
            db.execute(f"UPDATE pedidos SET {sets} WHERE id = ?", (*campos.values(), pedido_id))

    # ---------- entrada ----------
    def adicionar(self, pedido_id: str, dados: dict, reenviar: bool = False) -> str:
        """Registra o pedido e coloca na fila. Devolve o estado atual.

        O mesmo pedido_id enviado de novo não gera um segundo email,
        a menos que `reenviar` seja verdadeiro ou o pedido anterior tenha dado erro.
        """
        existente = self.obter(pedido_id)
        if existente and existente.estado in ("pendente", "processando"):
            return existente.estado
        if existente and existente.estado == "enviado" and not reenviar:
            return existente.estado
        agora = _agora()
        with self._trava, self._conectar() as db:
            db.execute(
                """INSERT INTO pedidos (id, estado, dados, tentativas, erro, criado_em, atualizado_em)
                   VALUES (?, 'pendente', ?, 0, NULL, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET estado = 'pendente', dados = excluded.dados,
                       tentativas = 0, erro = NULL, atualizado_em = excluded.atualizado_em""",
                (pedido_id, json.dumps(dados, ensure_ascii=False), agora, agora),
            )
        self._fila.put(pedido_id)
        return "pendente"

    # ---------- processamento ----------
    def processar(self, pedido_id: str) -> None:
        pedido = self.obter(pedido_id)
        if not pedido or pedido.estado not in ("pendente", "processando"):
            return
        tentativa = pedido.tentativas + 1
        self._atualizar(pedido_id, estado="processando", tentativas=tentativa)
        try:
            tarot = pedido.dados.get("produto") == "tarot"
            if tarot:
                nascimento, email = None, pedido.dados["email"]
                nome_pessoa = pedido.dados["nome"]
            else:
                nascimento, email = dados_do_pedido(pedido.dados, self.config.geonames_usuario)
                nome_pessoa = nascimento.nome
            textos = Textos(self.config.pasta_textos)
            destinatario = pedido.dados.get("nome_destinatario") or nome_pessoa
            url_logo = None
            if self.config.url_publica and (self.config.pasta_marca / "logo.png").is_file():
                url_logo = f"{self.config.url_publica}/marca/logo.png"
            if tarot:
                # Semente = pedido + segredo: o mesmo pedido sorteia sempre as mesmas cartas
                tiragem = sortear(
                    nome_pessoa, pedido.dados["tema_tarot"], pedido.dados.get("pergunta_tarot"),
                    f"{pedido_id}|{self.config.segredo_webhook}",
                )
                pdf = gerar_pdf_tarot(tiragem, textos, self.config.pasta_marca)
                assunto = f"A Tiragem de Tarot de {nome_pessoa} chegou ✨"
                html = html_email_tarot(destinatario, nome_pessoa, url_logo)
                arquivo = f"Tiragem de Tarot - {nome_pessoa}.pdf"
            elif pedido.dados.get("produto") == "sinastria":
                pessoa2 = segunda_pessoa(pedido.dados, self.config.geonames_usuario)
                pdf = gerar_pdf_sinastria(calcular_sinastria(nascimento, pessoa2), textos, self.config.pasta_marca)
                casal = f"{primeiro_nome(nascimento.nome)} e {primeiro_nome(pessoa2.nome)}"
                assunto = f"A Sinastria de {casal} chegou ✨"
                html = html_email_sinastria(destinatario, casal, url_logo)
                arquivo = f"Sinastria - {casal}.pdf"
            elif pedido.dados.get("produto") == "revolucao":
                ano, cidade_aniversario = dados_revolucao(pedido.dados, self.config.geonames_usuario)
                revolucao = calcular_revolucao(nascimento, ano, cidade_aniversario)
                pdf = gerar_pdf_revolucao(revolucao, textos, self.config.pasta_marca)
                assunto = f"A Revolução Solar {ano} de {nascimento.nome} chegou ✨"
                html = html_email_revolucao(destinatario, nascimento.nome, ano, url_logo)
                arquivo = f"Revolução Solar {ano} - {nascimento.nome}.pdf"
            elif pedido.dados.get("produto") == "previsoes":
                ano = ano_previsoes(pedido.dados)
                pdf = gerar_pdf_previsoes(calcular_previsoes(nascimento, ano), textos, self.config.pasta_marca)
                assunto = f"As Previsões {ano} de {nascimento.nome} chegaram ✨"
                html = html_email_previsoes(destinatario, nascimento.nome, ano, url_logo)
                arquivo = f"Previsões {ano} - {nascimento.nome}.pdf"
            elif pedido.dados.get("produto") == "dinheiro":
                pdf = gerar_pdf_dinheiro(calcular_dinheiro(nascimento), textos, self.config.pasta_marca)
                assunto = f"O Mapa do Dinheiro de {nascimento.nome} chegou ✨"
                html = html_email_dinheiro(destinatario, nascimento.nome, url_logo)
                arquivo = f"Mapa do Dinheiro - {nascimento.nome}.pdf"
            elif pedido.dados.get("produto") == "sexualidade":
                pdf = gerar_pdf_sexualidade(calcular_sexualidade(nascimento), textos, self.config.pasta_marca)
                assunto = f"O Mapa da Sexualidade de {nascimento.nome} chegou ✨"
                html = html_email_sexualidade(destinatario, nascimento.nome, url_logo)
                arquivo = f"Mapa da Sexualidade - {nascimento.nome}.pdf"
            else:
                pdf = gerar_pdf(calcular_mapa(nascimento), textos, self.config.pasta_marca)
                assunto = f"O Mapa Astral de {nascimento.nome} chegou ✨"
                html = html_email_cliente(destinatario, nascimento.nome, url_logo)
                arquivo = f"Mapa Astral - {nascimento.nome}.pdf"
            if textos.faltantes:
                log.warning("pedido %s: textos faltando: %s", pedido_id, ", ".join(textos.faltantes))
            (self.pasta_pdfs / f"{pedido_id}.pdf").write_bytes(pdf)
            enviar_email(
                self.config.brevo_chave_api,
                (self.config.nome_remetente, self.config.email_remetente),
                (destinatario, email),
                assunto,
                html,
                anexo=(arquivo, pdf),
            )
            self._atualizar(pedido_id, estado="enviado", erro=None)
            log.info("pedido %s enviado", pedido_id)
        except Exception as e:  # noqa: BLE001 - qualquer falha precisa ser registrada
            definitivo = isinstance(e, (ErroDados, ErroCidade)) or tentativa >= MAX_TENTATIVAS
            log.exception("pedido %s falhou (tentativa %s)", pedido_id, tentativa)
            if definitivo:
                self._atualizar(pedido_id, estado="erro", erro=str(e)[:1000])
                self._avisar_admin(pedido_id, str(e))
            else:
                self._atualizar(pedido_id, estado="pendente", erro=str(e)[:1000])
                espera = 60 * tentativa
                threading.Timer(espera, self._fila.put, args=(pedido_id,)).start()

    def _avisar_admin(self, pedido_id: str, erro: str) -> None:
        if not (self.config.email_admin and self.config.brevo_chave_api):
            return
        try:
            enviar_email(
                self.config.brevo_chave_api,
                (self.config.nome_remetente, self.config.email_remetente),
                ("Admin", self.config.email_admin),
                f"[GuiaAstral] Falha no pedido {pedido_id}",
                f"<p>O PDF do pedido <b>{pedido_id}</b> não foi enviado.</p>"
                f"<p>Erro: <code>{erro[:500]}</code></p>"
                "<p>Corrija os dados no WooCommerce e use a ação “Reenviar mapa astral” no pedido.</p>",
            )
        except Exception:  # noqa: BLE001
            log.exception("não consegui avisar o admin sobre o pedido %s", pedido_id)

    def limpar_antigos(self) -> int:
        """Apaga pedidos e PDFs mais antigos que DIAS_RETENCAO."""
        limite = (datetime.now(timezone.utc) - timedelta(days=DIAS_RETENCAO)).isoformat()
        with self._trava, self._conectar() as db:
            ids = [r[0] for r in db.execute("SELECT id FROM pedidos WHERE criado_em < ?", (limite,))]
            db.execute("DELETE FROM pedidos WHERE criado_em < ?", (limite,))
        for pedido_id in ids:
            (self.pasta_pdfs / f"{pedido_id}.pdf").unlink(missing_ok=True)
        return len(ids)

    # ---------- trabalhador em segundo plano ----------
    def iniciar(self) -> None:
        with self._conectar() as db:
            pendentes = [
                r[0] for r in db.execute("SELECT id FROM pedidos WHERE estado IN ('pendente', 'processando')")
            ]
        for pedido_id in pendentes:
            self._fila.put(pedido_id)
        threading.Thread(target=self._laco, name="fila-pedidos", daemon=True).start()

    def parar(self) -> None:
        self._parar.set()

    def _laco(self) -> None:
        ultima_limpeza = 0.0
        while not self._parar.is_set():
            if time.time() - ultima_limpeza > 24 * 3600:
                try:
                    apagados = self.limpar_antigos()
                    if apagados:
                        log.info("limpeza LGPD: %s pedidos antigos apagados", apagados)
                except Exception:  # noqa: BLE001
                    log.exception("falha na limpeza de pedidos antigos")
                ultima_limpeza = time.time()
            try:
                pedido_id = self._fila.get(timeout=5)
            except queue.Empty:
                continue
            self.processar(pedido_id)
