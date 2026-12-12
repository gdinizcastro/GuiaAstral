"""API HTTP do serviço de mapas (FastAPI).

Rotas:
  GET  /saude              -> verifica se o serviço está no ar
  GET  /cidades?q=...      -> sugestões de cidades para o formulário do site
  POST /pedidos            -> o WordPress avisa que um pedido foi pago (assinado)
  GET  /pedidos/{id}       -> estado de um pedido (assinado)
  GET  /pedidos/{id}/pdf   -> o PDF gerado, para o download em "Minha conta" (assinado)
  POST /gratis             -> resumo do mapa grátis + registro do contato (assinado)
  GET  /imagens/{nome}     -> imagem da roda usada no email do mapa grátis (público)
  GET  /marca/logo.png     -> logo para os emails (público)
  GET  /diario?data=...    -> horóscopo dos 12 signos e energias do dia (público)
  POST /clientes           -> email de quem comprou entra na lista da Brevo (assinado)
  POST /diario/teste       -> envia um email de teste do horóscopo (assinado)
  POST /diario/inscrever   -> inscrição no "Receba todo dia" (assinado)
  GET|POST /diario/cancelar?e=...&t=... -> cancela o envio (link assinado, no email)
  GET  /push/chave         -> chave pública VAPID das notificações (público)
  POST /push/inscrever     -> aparelho passa a receber notificações (assinado)
  POST /push/cancelar      -> aparelho deixa de receber (assinado)
  POST /push/enviar        -> aviso manual do painel, para todos ou um signo (assinado)
  GET  /push/resumo        -> quantos aparelhos e últimos avisos (assinado)
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Literal
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, ValidationError, model_validator

from . import __version__
from .calculo import DadosNascimento, ErroDados, calcular_mapa
from .cidades import ErroCidade, buscar_cidades, cidade_por_id, configurar_cache
from .diario import CacheDiario, hoje
from .config import Config
from .gratis import Limite, pasta_imagens, processar_lead, resumo_gratis
from .inscritos import (
    Agendador,
    Inscritos,
    cancelar_inscricao,
    enviar_teste,
    inscrever_e_dar_boas_vindas,
    pagina_cancelamento,
    token_valido,
)
from .listas import adicionar_contato
from .pedidos import Fila
from .push import (
    AgendadorPush,
    Assinaturas,
    ChavesVapid,
    endpoint_permitido,
    enviar_campanha,
    enviar_um,
    url_do_site,
)
from .textos import Textos

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("guiaastral.api")

TOLERANCIA_SEGUNDOS = 300

config = Config.do_ambiente()
fila = Fila(config)
limite_gratis = Limite(config.limite_gratis_hora)
diario = CacheDiario(config.pasta_textos)
inscritos = Inscritos(config)
agendador = Agendador(config, inscritos, diario)
chaves_vapid = ChavesVapid(config.pasta_dados)
assinaturas_push = Assinaturas(config)
agendador_push = AgendadorPush(config, chaves_vapid, assinaturas_push, diario)


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    fila.iniciar()
    agendador.iniciar()
    agendador_push.iniciar()
    yield
    agendador_push.parar()
    agendador.parar()
    fila.parar()


configurar_cache(config.pasta_dados / "cache-cidades")

app = FastAPI(title="GuiaAstral", version=__version__, lifespan=ciclo_de_vida, docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(config.origens_permitidas),
    allow_methods=["GET"],
    allow_headers=[],
)


def assinatura(segredo: str, carimbo: str, corpo: bytes) -> str:
    """HMAC-SHA256 de "<carimbo>.<corpo>" em hexadecimal. O plugin do WordPress faz o mesmo."""
    mensagem = carimbo.encode() + b"." + corpo
    return hmac.new(segredo.encode(), mensagem, hashlib.sha256).hexdigest()


async def verificar_assinatura(request: Request) -> bytes:
    if not config.segredo_webhook:
        raise HTTPException(503, "SEGREDO_WEBHOOK não configurado no servidor")
    carimbo = request.headers.get("X-GuiaAstral-Carimbo", "")
    recebida = request.headers.get("X-GuiaAstral-Assinatura", "")
    if not carimbo.isdigit() or abs(time.time() - int(carimbo)) > TOLERANCIA_SEGUNDOS:
        raise HTTPException(401, "carimbo de tempo ausente ou expirado")
    corpo = await request.body()
    esperada = assinatura(config.segredo_webhook, carimbo, corpo)
    if not hmac.compare_digest(esperada, recebida):
        raise HTTPException(401, "assinatura inválida")
    return corpo


class CidadeEntrada(BaseModel):
    geonames_id: int | None = None
    nome: str | None = None
    estado: str = ""
    pais: str = ""
    lat: float | None = None
    lng: float | None = None
    fuso: str | None = None


class PessoaEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    data_nascimento: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    hora_nascimento: str | None = Field(default=None, pattern=r"^\d{1,2}:\d{2}$")
    cidade: CidadeEntrada


class PedidoEntrada(BaseModel):
    pedido_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    # Quem recebe o email (o comprador), quando o mapa é de outra pessoa
    nome_destinatario: str | None = Field(default=None, max_length=120)
    # Obrigatórios em todos os produtos, menos no tarot (que não usa dados de nascimento)
    data_nascimento: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    hora_nascimento: str | None = Field(default=None, pattern=r"^\d{1,2}:\d{2}$")
    cidade: CidadeEntrada | None = None
    # "mapa" (mapa astral), "sinastria" (precisa de pessoa2) ou
    # "revolucao" (revolução solar: precisa da hora, de ano_revolucao e de cidade_revolucao) ou
    # "previsoes" (previsões do ano: precisa de ano_previsoes; a hora é opcional) ou
    # "dinheiro" (mapa do dinheiro: precisa da hora) ou
    # "sexualidade" (mapa da sexualidade, 18+: precisa da hora e de maior_de_idade) ou
    # "tarot" (tiragem de 5 cartas: precisa de tema; pergunta é opcional; sem dados de nascimento)
    produto: Literal["mapa", "sinastria", "revolucao", "previsoes", "dinheiro", "sexualidade", "tarot"] = "mapa"
    tema_tarot: Literal["geral", "amor", "trabalho", "crescimento"] | None = None
    pergunta_tarot: str | None = Field(default=None, max_length=300)
    pessoa2: PessoaEntrada | None = None
    ano_revolucao: int | None = Field(default=None, ge=1901, le=2200)
    # Cidade onde a pessoa vai estar no aniversário
    cidade_revolucao: CidadeEntrada | None = None
    ano_previsoes: int | None = Field(default=None, ge=1901, le=2200)
    # Confirmação de 18 anos ou mais (obrigatória no mapa da sexualidade)
    maior_de_idade: bool = False
    reenviar: bool = False

    @model_validator(mode="after")
    def dados_do_produto(self):
        if self.produto == "tarot":
            if not self.tema_tarot:
                raise ValueError("o tarot precisa de tema_tarot")
            return self
        if not self.data_nascimento or not self.cidade:
            raise ValueError("faltam data_nascimento e cidade")
        if self.produto == "sinastria" and not self.pessoa2:
            raise ValueError("a sinastria precisa dos dados da segunda pessoa (pessoa2)")
        if self.produto == "revolucao":
            if not self.hora_nascimento:
                raise ValueError("a revolução solar precisa da hora de nascimento")
            if not self.ano_revolucao or not self.cidade_revolucao:
                raise ValueError("a revolução solar precisa de ano_revolucao e cidade_revolucao")
        if self.produto == "previsoes" and not self.ano_previsoes:
            raise ValueError("as previsões do ano precisam de ano_previsoes")
        if self.produto == "dinheiro" and not self.hora_nascimento:
            raise ValueError("o mapa do dinheiro precisa da hora de nascimento")
        if self.produto == "sexualidade":
            if not self.hora_nascimento:
                raise ValueError("o mapa da sexualidade precisa da hora de nascimento")
            if not self.maior_de_idade:
                raise ValueError("o mapa da sexualidade exige a confirmação de maioridade")
        return self


class GratisEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=80)
    data_nascimento: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    hora_nascimento: str | None = Field(default=None, pattern=r"^\d{1,2}:\d{2}$")
    geonames_id: int = Field(gt=0)
    email: EmailStr | None = None
    # Só dígitos, com código do país (ex.: 5511999998888)
    whatsapp: str | None = Field(default=None, pattern=r"^\d{10,15}$")
    consentimento: bool
    url_oferta: str | None = Field(default=None, max_length=300, pattern=r"^https://")

    @model_validator(mode="after")
    def contato_e_consentimento(self):
        if not self.email and not self.whatsapp:
            raise ValueError("informe email ou WhatsApp")
        if not self.consentimento:
            raise ValueError("é preciso aceitar receber o resultado e as novidades")
        return self


@app.get("/imagens/{nome}")
def imagem_email(nome: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}\.png", nome):
        raise HTTPException(404, "imagem não encontrada")
    arquivo = pasta_imagens(config) / nome
    if not arquivo.is_file():
        raise HTTPException(404, "imagem não encontrada")
    return FileResponse(arquivo, media_type="image/png", headers={"Cache-Control": "public, max-age=2592000"})


@app.get("/marca/logo.png")
def logo_email():
    arquivo = config.pasta_marca / "logo.png"
    if not arquivo.is_file():
        raise HTTPException(404, "logo não encontrada")
    return FileResponse(arquivo, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/saude")
def saude():
    return {"ok": True, "versao": __version__}


@app.get("/diario")
async def conteudo_do_dia(data: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")):
    """Horóscopo dos 12 signos e energias do dia. Sem data = hoje no horário de Brasília."""
    try:
        dia = date.fromisoformat(data) if data else hoje()
    except ValueError:
        raise HTTPException(422, "data inválida")
    if abs((dia - hoje()).days) > 400:
        raise HTTPException(422, "data fora do intervalo permitido")
    resultado = await run_in_threadpool(diario.obter, dia)
    return JSONResponse(resultado, headers={"Cache-Control": "public, max-age=600"})


class ClienteEntrada(BaseModel):
    email: EmailStr
    nome: str = Field(default="", max_length=120)


SIGNOS_VALIDOS = (
    "aries", "touro", "gemeos", "cancer", "leao", "virgem",
    "libra", "escorpiao", "sagitario", "capricornio", "aquario", "peixes",
)


class InscricaoEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=80)
    email: EmailStr
    signo: Literal[SIGNOS_VALIDOS]  # type: ignore[valid-type]
    consentimento: Literal[True]


@app.post("/clientes", status_code=202)
async def novo_cliente(request: Request):
    corpo = await verificar_assinatura(request)
    try:
        cliente = ClienteEntrada.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    # Síncrono de propósito: se a Brevo falhar, o WordPress recebe 502 e tenta de novo depois.
    ok = await run_in_threadpool(
        adicionar_contato, config, config.brevo_lista_clientes, str(cliente.email), cliente.nome.strip()
    )
    if not ok:
        raise HTTPException(502, "não foi possível colocar o contato na lista da Brevo")
    return {"ok": True}


@app.post("/diario/inscrever", status_code=202)
async def inscrever_diario(request: Request, tarefas: BackgroundTasks):
    corpo = await verificar_assinatura(request)
    try:
        entrada = InscricaoEntrada.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    email = str(entrada.email).strip().lower()
    nova = await run_in_threadpool(inscritos.inscrever, email, entrada.nome.strip(), entrada.signo)
    if nova:
        tarefas.add_task(inscrever_e_dar_boas_vindas, config, inscritos, diario, email, entrada.nome.strip(), entrada.signo)
    return {"ok": True, "nova": nova}


class TesteEntrada(BaseModel):
    email: EmailStr
    nome: str = Field(default="Teste", max_length=80)
    signo: Literal[SIGNOS_VALIDOS]  # type: ignore[valid-type]


@app.post("/diario/teste")
async def teste_diario(request: Request):
    """Envia uma vez o email do horóscopo para o endereço indicado (não inscreve ninguém)."""
    corpo = await verificar_assinatura(request)
    try:
        entrada = TesteEntrada.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    try:
        await run_in_threadpool(
            enviar_teste, config, diario, str(entrada.email), entrada.nome.strip() or "Teste", entrada.signo
        )
    except Exception as e:  # noqa: BLE001
        log.warning("email de teste do diário falhou: %r", e)
        raise HTTPException(502, f"não foi possível enviar o email: {e}")
    return {"ok": True}


@app.api_route("/diario/cancelar", methods=["GET", "POST"], response_class=HTMLResponse)
async def cancelar_diario(e: str = Query(default="", max_length=200), t: str = Query(default="", max_length=64)):
    if not token_valido(config.segredo_webhook, e, t):
        return HTMLResponse(
            pagina_cancelamento("Link inválido", "Este link de cancelamento não é válido. Responda a um dos nossos emails e cancelamos para você."),
            status_code=400,
        )
    await run_in_threadpool(cancelar_inscricao, config, inscritos, e)
    return HTMLResponse(
        pagina_cancelamento("Pronto, cancelado", "Você não vai mais receber o horóscopo diário por email. Se foi sem querer, é só se inscrever de novo no site.")
    )


# ---------------------------------------------------------------- notificações push


class PushInscricao(BaseModel):
    endpoint: str = Field(min_length=10, max_length=1000)
    p256dh: str = Field(min_length=20, max_length=200, pattern=r"^[A-Za-z0-9_-]+=*$")
    auth: str = Field(min_length=8, max_length=100, pattern=r"^[A-Za-z0-9_-]+=*$")
    signo: Literal[SIGNOS_VALIDOS] | None = None  # type: ignore[valid-type]
    diario: bool = True
    origem: Literal["app", "site"] = "site"
    antigo: str | None = Field(default=None, max_length=1000)
    boas_vindas: bool = True


class PushCancelamento(BaseModel):
    endpoint: str = Field(min_length=10, max_length=1000)


class PushAviso(BaseModel):
    titulo: str = Field(min_length=1, max_length=70)
    texto: str = Field(min_length=1, max_length=200)
    url: str = Field(default="", max_length=300)
    signo: Literal[SIGNOS_VALIDOS] | None = None  # type: ignore[valid-type]
    # Só para este aparelho (botão "testar no meu navegador" do painel)
    apenas: str | None = Field(default=None, max_length=1000)


def _validar(modelo, corpo: bytes):
    try:
        return modelo.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))


def _boas_vindas_push(endpoint: str, signo: str | None, origem: str) -> None:
    from .diario import hoje as _hoje
    from .push import SITE, com_origem_app

    a = assinaturas_push.obter(endpoint)
    if not a:
        return
    nome = SIGNOS_NOMES.get(signo or "", "")
    texto = (
        f"Pronto! Todo dia às {config.hora_push_diario}h você recebe aqui o horóscopo de {nome}."
        if nome
        else f"Pronto! Todo dia às {config.hora_push_diario}h você recebe aqui as energias do dia."
    )
    dados = {"titulo": "GuiaAstral ✨", "texto": texto, "url": com_origem_app(SITE + "/app/", origem), "tag": "boas-vindas"}
    assinaturas_push.registrar_resultado(endpoint, enviar_um(chaves_vapid, config.vapid_contato, a, dados))
    # Quem se inscreve depois da hora do envio só recebe o horóscopo a partir de amanhã.
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    if agora.hour >= config.hora_push_diario:
        assinaturas_push.marcar_diario(endpoint, _hoje())


SIGNOS_NOMES = {
    "aries": "Áries", "touro": "Touro", "gemeos": "Gêmeos", "cancer": "Câncer", "leao": "Leão", "virgem": "Virgem",
    "libra": "Libra", "escorpiao": "Escorpião", "sagitario": "Sagitário", "capricornio": "Capricórnio",
    "aquario": "Aquário", "peixes": "Peixes",
}


@app.get("/push/chave")
async def push_chave():
    chave = await run_in_threadpool(lambda: chaves_vapid.publica)
    return {"chave": chave}


@app.post("/push/inscrever", status_code=202)
async def push_inscrever(request: Request, tarefas: BackgroundTasks):
    entrada = _validar(PushInscricao, await verificar_assinatura(request))
    if not endpoint_permitido(entrada.endpoint):
        raise HTTPException(422, "endereço de notificação não reconhecido")
    novo = await run_in_threadpool(
        assinaturas_push.salvar,
        entrada.endpoint, entrada.p256dh, entrada.auth, entrada.signo, entrada.diario, entrada.origem, entrada.antigo,
    )
    if novo and entrada.boas_vindas and not entrada.antigo:
        tarefas.add_task(_boas_vindas_push, entrada.endpoint, entrada.signo, entrada.origem)
    return {"ok": True, "novo": novo}


@app.post("/push/cancelar")
async def push_cancelar(request: Request):
    entrada = _validar(PushCancelamento, await verificar_assinatura(request))
    removido = await run_in_threadpool(assinaturas_push.remover, entrada.endpoint)
    return {"ok": True, "removido": removido}


@app.post("/push/enviar", status_code=202)
async def push_enviar(request: Request, tarefas: BackgroundTasks):
    entrada = _validar(PushAviso, await verificar_assinatura(request))
    url = url_do_site(entrada.url)
    if not url:
        raise HTTPException(422, "o link precisa ser de guiaastral.shop")
    if entrada.apenas:
        a = await run_in_threadpool(assinaturas_push.obter, entrada.apenas)
        if not a:
            raise HTTPException(404, "este navegador ainda não está inscrito nas notificações")
        alvos = [a]
    else:
        alvos = await run_in_threadpool(assinaturas_push.todas, entrada.signo)
    campanha = await run_in_threadpool(
        assinaturas_push.nova_campanha,
        ("[teste] " if entrada.apenas else "") + entrada.titulo.strip(), entrada.texto.strip(), url, entrada.signo,
    )
    tarefas.add_task(
        enviar_campanha, config, chaves_vapid, assinaturas_push, campanha,
        entrada.titulo.strip(), entrada.texto.strip(), url, alvos,
    )
    return {"ok": True, "campanha": campanha, "na_fila": len(alvos)}


@app.get("/push/resumo")
async def push_resumo(request: Request):
    await verificar_assinatura(request)
    return await run_in_threadpool(assinaturas_push.resumo)


@app.get("/cidades")
def cidades(q: str = Query(min_length=2, max_length=80), pais: str = Query(default="", max_length=2)):
    try:
        resultado = buscar_cidades(q, config.geonames_usuario, pais.upper())
    except ErroCidade as e:
        log.warning("busca de cidade falhou: %s", e)
        raise HTTPException(502, "busca de cidades indisponível no momento")
    return [c.como_dict() for c in resultado]


@app.post("/pedidos", status_code=202)
async def novo_pedido(request: Request):
    corpo = await verificar_assinatura(request)
    try:
        pedido = PedidoEntrada.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    dados = pedido.model_dump(exclude={"reenviar", "pedido_id"})
    estado = fila.adicionar(pedido.pedido_id, dados, reenviar=pedido.reenviar)
    return {"pedido_id": pedido.pedido_id, "estado": estado}


@app.get("/pedidos/{pedido_id}")
async def estado_pedido(pedido_id: str, request: Request):
    await verificar_assinatura(request)
    pedido = fila.obter(pedido_id)
    if not pedido:
        raise HTTPException(404, "pedido não encontrado")
    return {
        "pedido_id": pedido.id,
        "estado": pedido.estado,
        "tentativas": pedido.tentativas,
        "erro": pedido.erro,
        "atualizado_em": pedido.atualizado_em,
    }


@app.get("/pedidos/{pedido_id}/pdf")
async def pdf_pedido(pedido_id: str, request: Request):
    await verificar_assinatura(request)
    pedido = fila.obter(pedido_id)
    arquivo = fila.pasta_pdfs / f"{pedido_id}.pdf"
    if not pedido or pedido.estado != "enviado" or not arquivo.is_file():
        raise HTTPException(404, "PDF não disponível")
    nome = {"sinastria": "Sinastria.pdf", "revolucao": "Revolução Solar.pdf", "previsoes": "Previsões do Ano.pdf",
            "dinheiro": "Mapa do Dinheiro.pdf", "sexualidade": "Mapa da Sexualidade.pdf",
            "tarot": "Tiragem de Tarot.pdf"}.get(
        pedido.dados.get("produto"), "Mapa Astral.pdf"
    )
    return FileResponse(arquivo, media_type="application/pdf", filename=nome)


@app.post("/gratis")
async def mapa_gratis(request: Request, tarefas: BackgroundTasks):
    corpo = await verificar_assinatura(request)
    try:
        entrada = GratisEntrada.model_validate_json(corpo)
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    if not limite_gratis.permitir():
        raise HTTPException(429, "muitos mapas grátis na última hora; tente mais tarde")

    def calcular():
        cidade = cidade_por_id(entrada.geonames_id, config.geonames_usuario)
        hora = minuto = None
        if entrada.hora_nascimento:
            hora, minuto = (int(x) for x in entrada.hora_nascimento.split(":"))
        dados = DadosNascimento(entrada.nome.strip(), date.fromisoformat(entrada.data_nascimento), hora, minuto, cidade)
        return resumo_gratis(calcular_mapa(dados), Textos(config.pasta_textos))

    try:
        resumo = await run_in_threadpool(calcular)
    except ErroCidade as e:
        log.warning("mapa grátis: cidade falhou: %s", e)
        raise HTTPException(502, "busca de cidades indisponível no momento")
    except (ErroDados, ValueError) as e:
        raise HTTPException(422, str(e))

    lead = {
        "nome": entrada.nome.strip(),
        "email": entrada.email,
        "whatsapp": entrada.whatsapp,
        "consentimento": True,
        "origem": "mapa-gratis",
    }
    tarefas.add_task(processar_lead, config, lead, resumo, entrada.url_oferta)
    return resumo
