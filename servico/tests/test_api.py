import json
import time

from fastapi.testclient import TestClient

from guiaastral import api

cliente = TestClient(api.app)  # sem "with": o trabalhador da fila não é iniciado

PEDIDO = {
    "pedido_id": "1001",
    "nome": "Ana Teste",
    "email": "ana@example.com",
    "data_nascimento": "1990-05-21",
    "hora_nascimento": "08:15",
    "cidade": {"nome": "Recife", "lat": -8.05, "lng": -34.9, "fuso": "America/Recife"},
}


def _assinado(corpo: bytes, carimbo: str | None = None, segredo: str = "segredo-de-teste"):
    carimbo = carimbo or str(int(time.time()))
    return {
        "X-GuiaAstral-Carimbo": carimbo,
        "X-GuiaAstral-Assinatura": api.assinatura(segredo, carimbo, corpo),
        "Content-Type": "application/json",
    }


def test_saude():
    assert cliente.get("/saude").json()["ok"] is True


def test_pedido_assinado_entra_na_fila():
    corpo = json.dumps(PEDIDO).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    assert r.json()["estado"] == "pendente"
    # repetir o mesmo pedido não cria outro
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.json()["estado"] == "pendente"
    r = cliente.get("/pedidos/1001", headers=_assinado(b""))
    assert r.json()["estado"] == "pendente"


def test_assinatura_errada_e_recusada():
    corpo = json.dumps(PEDIDO).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo, segredo="errado"))
    assert r.status_code == 401


def test_carimbo_velho_e_recusado():
    corpo = json.dumps(PEDIDO).encode()
    velho = str(int(time.time()) - 3600)
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo, carimbo=velho))
    assert r.status_code == 401


def test_dados_invalidos_retornam_422():
    corpo = json.dumps({**PEDIDO, "email": "nao-e-email"}).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 422


def test_processar_pedido_gera_pdf_e_envia(monkeypatch):
    enviados = []
    monkeypatch.setattr(
        "guiaastral.pedidos.enviar_email", lambda *a, **k: enviados.append((a, k)) or "id"
    )
    dados = {k: v for k, v in PEDIDO.items() if k != "pedido_id"}
    api.fila.adicionar("2002", dados)
    api.fila.processar("2002")
    assert api.fila.obter("2002").estado == "enviado"
    assert (api.fila.pasta_pdfs / "2002.pdf").is_file()
    assert enviados[0][1]["anexo"][1].startswith(b"%PDF")

    r = cliente.get("/pedidos/2002/pdf", headers=_assinado(b""))
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert cliente.get("/pedidos/1001/pdf", headers=_assinado(b"")).status_code == 404


def test_pedido_de_sinastria():
    pessoa2 = {
        "nome": "Bruno Teste",
        "data_nascimento": "1988-11-02",
        "cidade": {"nome": "Belo Horizonte", "lat": -19.92, "lng": -43.94, "fuso": "America/Sao_Paulo"},
    }
    sem_pessoa2 = json.dumps({**PEDIDO, "pedido_id": "3001", "produto": "sinastria"}).encode()
    r = cliente.post("/pedidos", content=sem_pessoa2, headers=_assinado(sem_pessoa2))
    assert r.status_code == 422
    corpo = json.dumps({**PEDIDO, "pedido_id": "3002", "produto": "sinastria", "pessoa2": pessoa2}).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    dados = api.fila.obter("3002").dados
    assert dados["produto"] == "sinastria" and dados["pessoa2"]["nome"] == "Bruno Teste"


def test_pedido_de_revolucao_solar():
    sp = {"nome": "São Paulo", "lat": -23.55, "lng": -46.63, "fuso": "America/Sao_Paulo"}
    incompleto = json.dumps({**PEDIDO, "pedido_id": "4001", "produto": "revolucao"}).encode()
    assert cliente.post("/pedidos", content=incompleto, headers=_assinado(incompleto)).status_code == 422
    sem_hora = json.dumps(
        {**PEDIDO, "pedido_id": "4002", "produto": "revolucao", "hora_nascimento": None,
         "ano_revolucao": 2027, "cidade_revolucao": sp}
    ).encode()
    assert cliente.post("/pedidos", content=sem_hora, headers=_assinado(sem_hora)).status_code == 422
    corpo = json.dumps(
        {**PEDIDO, "pedido_id": "4003", "produto": "revolucao", "ano_revolucao": 2027, "cidade_revolucao": sp}
    ).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    dados = api.fila.obter("4003").dados
    assert dados["produto"] == "revolucao" and dados["ano_revolucao"] == 2027
    assert dados["cidade_revolucao"]["nome"] == "São Paulo"


def test_pedido_de_previsoes():
    incompleto = json.dumps({**PEDIDO, "pedido_id": "5001", "produto": "previsoes"}).encode()
    assert cliente.post("/pedidos", content=incompleto, headers=_assinado(incompleto)).status_code == 422
    corpo = json.dumps(
        {**PEDIDO, "pedido_id": "5002", "produto": "previsoes", "hora_nascimento": None, "ano_previsoes": 2027}
    ).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    dados = api.fila.obter("5002").dados
    assert dados["produto"] == "previsoes" and dados["ano_previsoes"] == 2027


def test_pedido_de_mapa_do_dinheiro():
    sem_hora = json.dumps({**PEDIDO, "pedido_id": "6001", "produto": "dinheiro", "hora_nascimento": None}).encode()
    assert cliente.post("/pedidos", content=sem_hora, headers=_assinado(sem_hora)).status_code == 422
    corpo = json.dumps({**PEDIDO, "pedido_id": "6002", "produto": "dinheiro"}).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    assert api.fila.obter("6002").dados["produto"] == "dinheiro"


def test_pedido_de_mapa_da_sexualidade():
    base = {**PEDIDO, "produto": "sexualidade"}
    sem_hora = json.dumps({**base, "pedido_id": "7001", "hora_nascimento": None, "maior_de_idade": True}).encode()
    assert cliente.post("/pedidos", content=sem_hora, headers=_assinado(sem_hora)).status_code == 422
    sem_18 = json.dumps({**base, "pedido_id": "7002"}).encode()
    assert cliente.post("/pedidos", content=sem_18, headers=_assinado(sem_18)).status_code == 422
    corpo = json.dumps({**base, "pedido_id": "7003", "maior_de_idade": True}).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    assert api.fila.obter("7003").dados["produto"] == "sexualidade"


def test_pedido_de_tarot_nao_pede_nascimento():
    base = {"pedido_id": "8001", "nome": "Ana", "email": "ana@example.com", "produto": "tarot"}
    sem_tema = json.dumps(base).encode()
    assert cliente.post("/pedidos", content=sem_tema, headers=_assinado(sem_tema)).status_code == 422
    corpo = json.dumps({**base, "tema_tarot": "amor", "pergunta_tarot": "Devo?"}).encode()
    r = cliente.post("/pedidos", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    assert api.fila.obter("8001").dados["produto"] == "tarot"
    # os outros produtos continuam exigindo os dados de nascimento
    sem_data = json.dumps({"pedido_id": "8002", "nome": "Ana", "email": "ana@example.com"}).encode()
    assert cliente.post("/pedidos", content=sem_data, headers=_assinado(sem_data)).status_code == 422
