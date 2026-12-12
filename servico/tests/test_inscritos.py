import json
import time
from datetime import date

from fastapi.testclient import TestClient

from guiaastral import api, inscritos as ins
from guiaastral.diario import montar_diario

cliente = TestClient(api.app)


def _assinado(corpo: bytes):
    carimbo = str(int(time.time()))
    return {
        "X-GuiaAstral-Carimbo": carimbo,
        "X-GuiaAstral-Assinatura": api.assinatura("segredo-de-teste", carimbo, corpo),
        "Content-Type": "application/json",
    }


def test_cliente_entra_na_lista(monkeypatch):
    chamadas = []
    monkeypatch.setattr(api, "adicionar_contato", lambda cfg, lista, email, nome: chamadas.append((lista, email, nome)) or True)
    corpo = json.dumps({"email": "Ana@Example.com", "nome": "Ana Souza"}).encode()
    r = cliente.post("/clientes", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202
    assert chamadas == [(3, "Ana@example.com", "Ana Souza")]


def test_cliente_falha_da_brevo_devolve_502(monkeypatch):
    monkeypatch.setattr(api, "adicionar_contato", lambda *a: False)
    corpo = json.dumps({"email": "ana@example.com"}).encode()
    assert cliente.post("/clientes", content=corpo, headers=_assinado(corpo)).status_code == 502


def test_clientes_exige_assinatura():
    assert cliente.post("/clientes", json={"email": "a@b.com"}).status_code == 401


def test_inscricao_e_cancelamento(monkeypatch):
    enviados = []
    monkeypatch.setattr(api, "inscrever_e_dar_boas_vindas", lambda *a: enviados.append(a[3]))
    corpo = json.dumps({"nome": "Bia", "email": "bia@example.com", "signo": "leao", "consentimento": True}).encode()
    r = cliente.post("/diario/inscrever", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202 and r.json()["nova"] is True
    assert enviados == ["bia@example.com"]
    # repetir não manda boas-vindas de novo
    r = cliente.post("/diario/inscrever", content=corpo, headers=_assinado(corpo))
    assert r.json()["nova"] is False and len(enviados) == 1
    # cancelar pelo link do email
    t = ins.token_cancelar("segredo-de-teste", "bia@example.com")
    assert cliente.get("/diario/cancelar", params={"e": "bia@example.com", "t": "errado"}).status_code == 400
    assert cliente.get("/diario/cancelar", params={"e": "bia@example.com", "t": t}).status_code == 200
    assert api.inscritos.pendentes(date(2099, 1, 1)) == [] or all(p["email"] != "bia@example.com" for p in api.inscritos.pendentes(date(2099, 1, 1)))
    # voltar a se inscrever reativa
    r = cliente.post("/diario/inscrever", content=corpo, headers=_assinado(corpo))
    assert r.json()["nova"] is True


def test_inscricao_sem_consentimento_e_recusada():
    corpo = json.dumps({"nome": "Bia", "email": "bia@example.com", "signo": "leao", "consentimento": False}).encode()
    assert cliente.post("/diario/inscrever", content=corpo, headers=_assinado(corpo)).status_code == 422


def test_email_diario_tem_conteudo_e_cancelar():
    dia = date(2026, 12, 12)
    info = montar_diario(dia, api.config.pasta_textos)
    signo = info["signos"][4]
    html = ins.html_diario(info, signo, "Bia Souza", "https://x/cancelar?e=1", None, boas_vindas=True)
    assert "Bia" in html and signo["nome"] in html and "Cancelar o envio" in html and "A partir de agora" in html
    assert ins.assunto_diario(info, signo).startswith(signo["simbolo"])


def test_enviar_diario_marca_enviado(monkeypatch):
    envios = []
    monkeypatch.setattr(ins, "enviar_email", lambda *a, **k: envios.append(a[2][1]) or "id")
    cfg = api.config.__class__(**{**api.config.__dict__, "brevo_chave_api": "x"})
    banco = ins.Inscritos(cfg)
    banco.inscrever("carla@example.com", "Carla", "touro")
    dia = date(2026, 12, 12)
    ok, falhas = ins.enviar_diario(cfg, banco, api.diario, dia)
    assert "carla@example.com" in envios and falhas == 0
    # no mesmo dia não manda de novo
    envios.clear()
    ins.enviar_diario(cfg, banco, api.diario, dia)
    assert "carla@example.com" not in envios


def test_teste_diario_envia_sem_inscrever(monkeypatch):
    envios = []
    monkeypatch.setattr(api, "enviar_teste", lambda cfg, d, email, nome, signo: envios.append((email, signo)))
    corpo = json.dumps({"email": "dono@example.com", "nome": "Dono", "signo": "virgem"}).encode()
    r = cliente.post("/diario/teste", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 200 and envios == [("dono@example.com", "virgem")]

    def falha(*a):
        raise RuntimeError("Brevo respondeu 401")

    monkeypatch.setattr(api, "enviar_teste", falha)
    r = cliente.post("/diario/teste", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 502 and "401" in r.json()["detail"]


def test_email_diario_traz_produto_com_botao_e_sem_sexualidade():
    from guiaastral import promo

    dia = date(2026, 12, 12)
    info = montar_diario(dia, api.config.pasta_textos)
    assert all("sexualidade" not in p["caminho"] for p in promo.PADRAO)
    produto = promo.escolher(promo.PADRAO, dia, 4)
    html = ins.html_diario(info, info["signos"][4], "Bia", "https://x/c", None, False, produto, dia)
    assert produto["nome"] in html and "utm_campaign=2026-12-12" in html and "Cancelar o envio" in html
    # rodízio: dias seguidos mostram itens diferentes
    nomes = {promo.escolher(promo.PADRAO, date(2026, 12, d), 4)["nome"] for d in range(1, 8)}
    assert len(nomes) == len(promo.PADRAO)


def test_promos_json_personalizado(tmp_path):
    from guiaastral import promo

    (tmp_path / "promos.json").write_text('[{"nome": "X", "caminho": "/produto/x/", "preco": "R$ 1,00"}]', encoding="utf-8")
    assert promo.carregar(tmp_path)[0]["nome"] == "X"
    (tmp_path / "promos.json").write_text("quebrado", encoding="utf-8")
    assert promo.carregar(tmp_path) is promo.PADRAO
