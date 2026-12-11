import json

from fastapi.testclient import TestClient

from guiaastral import api, gratis
from guiaastral.cidades import Cidade
from guiaastral.config import Config
from guiaastral.textos import Textos, primeiro_paragrafo

from test_api import _assinado

cliente = TestClient(api.app)
RECIFE = Cidade(3390760, "Recife", "Pernambuco", "Brasil", -8.05, -34.9, "America/Recife")

ENTRADA = {
    "nome": "Ana Teste",
    "data_nascimento": "1990-05-21",
    "hora_nascimento": "08:15",
    "geonames_id": 3390760,
    "email": "ana@example.com",
    "consentimento": True,
    "url_oferta": "https://guiaastral.shop/produto/mapa-astral-completo/",
}


def _post(dados, monkeypatch):
    monkeypatch.setattr(api, "cidade_por_id", lambda geo_id, usuario: RECIFE)
    corpo = json.dumps(dados).encode()
    return cliente.post("/gratis", content=corpo, headers=_assinado(corpo))


def test_resumo_com_hora(monkeypatch):
    r = _post(ENTRADA, monkeypatch)
    assert r.status_code == 200, r.text
    resumo = r.json()
    titulos = [i["titulo"] for i in resumo["itens"]]
    assert titulos[0] == "Sol em Gêmeos"
    assert titulos[2].startswith("Ascendente em ")
    assert resumo["roda"].startswith("data:image/svg+xml;base64,")
    assert "Recife" in resumo["nascimento"]
    # o contato foi guardado (tarefa em segundo plano)
    linhas = (api.config.pasta_dados / "leads.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(linhas[-1])["email"] == "ana@example.com"


def test_sem_hora_e_so_whatsapp(monkeypatch):
    dados = {**ENTRADA, "hora_nascimento": None, "email": None, "whatsapp": "5581999998888"}
    r = _post(dados, monkeypatch)
    assert r.status_code == 200, r.text
    assert len(r.json()["itens"]) == 2
    assert any("Ascendente" in a for a in r.json()["avisos"])


def test_exige_contato_e_consentimento(monkeypatch):
    assert _post({**ENTRADA, "email": None}, monkeypatch).status_code == 422
    assert _post({**ENTRADA, "consentimento": False}, monkeypatch).status_code == 422


def test_sem_assinatura_e_recusado():
    r = cliente.post("/gratis", json=ENTRADA)
    assert r.status_code == 401


def test_primeiro_paragrafo():
    md = "# Título\n\nCom o **Sol** em _Áries_, você\ncomeça.\n\nSegundo."
    assert primeiro_paragrafo(md) == "Com o Sol em Áries, você começa."


def test_resumo_usa_pasta_resumo(tmp_path):
    (tmp_path / "planeta-signo").mkdir()
    (tmp_path / "planeta-signo" / "sol-aries.md").write_text("Longo.\n\nMais.", encoding="utf-8")
    textos = Textos(tmp_path)
    assert textos.resumo("planeta-signo/sol-aries") == "Longo."
    (tmp_path / "resumo" / "planeta-signo").mkdir(parents=True)
    (tmp_path / "resumo" / "planeta-signo" / "sol-aries.md").write_text("Curto.", encoding="utf-8")
    assert Textos(tmp_path).resumo("planeta-signo/sol-aries") == "Curto."
    assert textos.resumo("planeta-signo/lua-aries") is None


def test_contato_brevo_sem_email(tmp_path):
    config = Config.do_ambiente()
    lead = {"nome": "Ana Souza", "whatsapp": "5581999998888"}
    tentativas = gratis.tentativas_de_atributos(config, lead)
    assert tentativas[0] == {"NOME": "Ana", "WHATSAPP": "+5581999998888"}
    assert {"FIRSTNAME": "Ana", "SMS": "+5581999998888"} in tentativas
    assert tentativas[-1] == {}
    corpo = gratis._corpo_contato(config, lead, tentativas[0])
    assert corpo["ext_id"] == "whatsapp-5581999998888"
    assert corpo["attributes"]["WHATSAPP"] == "+5581999998888"


def test_brevo_tenta_outro_atributo_de_telefone(monkeypatch):
    config = Config.do_ambiente()
    config = config.__class__(**{**config.__dict__, "brevo_chave_api": "x", "brevo_lista_leads": 7})
    enviados = []

    class Resposta:
        def __init__(self, codigo):
            self.status_code, self.text = codigo, "erro"

    def post(url, json, headers, timeout):
        if url.endswith("/attributes/normal/TELEFONE"):
            return Resposta(201)
        enviados.append(json.get("attributes", {}))
        return Resposta(400 if "WHATSAPP" in json.get("attributes", {}) else 201)

    monkeypatch.setattr(gratis.httpx, "post", post)
    lead = {"nome": "Ana", "email": "ana@example.com", "whatsapp": "5581999998888"}
    assert gratis.enviar_lead_brevo(config, lead)
    assert enviados[-1] == {"NOME": "Ana", "SMS": "+5581999998888", "TELEFONE": "+5581999998888"}


def test_limite():
    limite = gratis.Limite(2)
    assert limite.permitir() and limite.permitir()
    assert not limite.permitir()


def test_email_com_roda_e_logo(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "cidade_por_id", lambda geo_id, usuario: RECIFE)
    from guiaastral.calculo import DadosNascimento, calcular_mapa
    from datetime import date

    mapa = calcular_mapa(DadosNascimento("Ana", date(1990, 5, 21), 8, 15, RECIFE))
    resumo = gratis.resumo_gratis(mapa, Textos(tmp_path))
    png = gratis.roda_png(resumo)
    assert png.startswith(b"\x89PNG")
    nome = gratis.salvar_imagem(api.config, png)
    r = cliente.get(f"/imagens/{nome}")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert cliente.get("/imagens/..%2Fpedidos.sqlite3").status_code == 404
    html = gratis.html_email_resumo(resumo, None, "https://x/imagens/a.png", "https://x/marca/logo.png")
    assert 'src="https://x/imagens/a.png"' in html and 'src="https://x/marca/logo.png"' in html


def test_brevo_salva_telefone_em_atributo_texto(monkeypatch):
    config = Config.do_ambiente()
    config = config.__class__(**{**config.__dict__, "brevo_chave_api": "x", "brevo_lista_leads": 7})
    gratis._telefone_pronto.clear()
    enviados, urls = [], []

    class Resposta:
        def __init__(self, codigo, texto="erro"):
            self.status_code, self.text = codigo, texto

    def post(url, json, headers, timeout):
        urls.append(url)
        if url.endswith("/attributes/normal/TELEFONE"):
            return Resposta(201)
        atributos = json.get("attributes", {})
        enviados.append(atributos)
        # número já usado em outro contato: WHATSAPP e SMS são recusados
        if "WHATSAPP" in atributos or "SMS" in atributos:
            return Resposta(400, '{"code":"duplicate_parameter"}')
        return Resposta(201)

    monkeypatch.setattr(gratis.httpx, "post", post)
    lead = {"nome": "Ana", "email": "ana@example.com", "whatsapp": "5581999998888"}
    assert gratis.enviar_lead_brevo(config, lead)
    assert enviados[-1] == {"NOME": "Ana", "TELEFONE": "+5581999998888"}
    assert sum(u.endswith("TELEFONE") for u in urls) == 1
