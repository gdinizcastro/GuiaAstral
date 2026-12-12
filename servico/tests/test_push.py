import base64
import json
import time
from datetime import date

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from guiaastral import api, push

cliente = TestClient(api.app)


def _assinado(corpo: bytes):
    carimbo = str(int(time.time()))
    return {
        "X-GuiaAstral-Carimbo": carimbo,
        "X-GuiaAstral-Assinatura": api.assinatura("segredo-de-teste", carimbo, corpo),
        "Content-Type": "application/json",
    }


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _aparelho(n: int = 1) -> dict:
    """Assinatura com chaves de verdade (como as que o Chrome cria)."""
    privada = ec.generate_private_key(ec.SECP256R1())
    publica = privada.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return {
        "endpoint": f"https://fcm.googleapis.com/fcm/send/aparelho-{n}-{time.time_ns()}",
        "p256dh": _b64(publica),
        "auth": _b64(b"0123456789abcdef"),
    }


class _Resposta:
    def __init__(self, status):
        self.status_code = status
        self.text = ""
        self.headers = {}
        self.reason = "x"


@pytest.fixture
def rede(monkeypatch):
    """Finge o serviço de push do Google: guarda o que foi enviado."""
    import pywebpush

    enviados = []
    status = {"valor": 201}

    def post(url, data=None, headers=None, timeout=None, **kw):
        enviados.append((url, headers, data))
        return _Resposta(status["valor"])

    monkeypatch.setattr(pywebpush.requests, "post", post)
    return enviados, status


def test_endpoint_permitido():
    assert push.endpoint_permitido("https://fcm.googleapis.com/fcm/send/abc")
    assert push.endpoint_permitido("https://updates.push.services.mozilla.com/wpush/v2/x")
    assert push.endpoint_permitido("https://web.push.apple.com/abc")
    assert not push.endpoint_permitido("http://fcm.googleapis.com/x")
    assert not push.endpoint_permitido("https://exemplo.com/fcm.googleapis.com")
    assert not push.endpoint_permitido("https://169.254.169.254/latest")


def test_links_so_do_site():
    assert push.url_do_site("/blog/") == "https://guiaastral.shop/blog/"
    assert push.url_do_site("https://guiaastral.shop/x") == "https://guiaastral.shop/x"
    assert push.url_do_site("") == "https://guiaastral.shop/app/"
    assert push.url_do_site("https://golpe.com/") is None
    assert push.url_do_site("//golpe.com/") is None
    assert push.com_origem_app("https://guiaastral.shop/a/#b", "app") == "https://guiaastral.shop/a/?origem=app#b"
    assert push.com_origem_app("https://guiaastral.shop/a/?x=1", "app") == "https://guiaastral.shop/a/?x=1&origem=app"
    assert push.com_origem_app("https://guiaastral.shop/a/", "site") == "https://guiaastral.shop/a/"


def test_chave_publica_e_estavel():
    r1 = cliente.get("/push/chave").json()["chave"]
    assert len(base64.urlsafe_b64decode(r1 + "==")) == 65  # ponto P-256 sem compressão
    outra = push.ChavesVapid(api.config.pasta_dados)
    assert outra.publica == r1  # lida do arquivo, não recriada


def test_inscrever_boas_vindas_e_cancelar(rede):
    enviados, _ = rede
    a = _aparelho()
    corpo = json.dumps({**a, "signo": "leao", "origem": "app"}).encode()
    r = cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202 and r.json()["novo"] is True
    # boas-vindas criptografada para o aparelho, com VAPID
    assert len(enviados) == 1
    url, cab, dados = enviados[0]
    assert url == a["endpoint"] and cab["content-encoding"] == "aes128gcm"
    assert cab["Authorization"].startswith("vapid ")
    assert isinstance(dados, bytes) and len(dados) > 50
    # repetir atualiza sem nova boas-vindas
    r = cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo))
    assert r.json()["novo"] is False and len(enviados) == 1
    corpo = json.dumps({"endpoint": a["endpoint"]}).encode()
    assert cliente.post("/push/cancelar", content=corpo, headers=_assinado(corpo)).json()["removido"] is True


def test_inscrever_recusa_endereco_estranho():
    a = {**_aparelho(), "endpoint": "https://meusite.com/receber"}
    corpo = json.dumps(a).encode()
    assert cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo)).status_code == 422


def test_push_exige_assinatura():
    assert cliente.post("/push/inscrever", json=_aparelho()).status_code == 401
    assert cliente.post("/push/enviar", json={"titulo": "a", "texto": "b"}).status_code == 401
    assert cliente.get("/push/resumo").status_code == 401


def test_aviso_para_um_signo_e_remove_aparelho_morto(rede):
    enviados, status = rede
    vivos = [_aparelho(i) for i in range(2)]
    for a in vivos:
        corpo = json.dumps({**a, "signo": "peixes", "boas_vindas": False}).encode()
        cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo))
    outro = _aparelho(9)
    corpo = json.dumps({**outro, "signo": "aries", "boas_vindas": False}).encode()
    cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo))
    assert enviados == []

    status["valor"] = 410  # o Google diz que o aparelho não existe mais
    corpo = json.dumps({"titulo": "Lua cheia hoje", "texto": "Veja o que muda", "url": "/blog/", "signo": "peixes"}).encode()
    r = cliente.post("/push/enviar", content=corpo, headers=_assinado(corpo))
    assert r.status_code == 202 and r.json()["na_fila"] == 2
    assert {u for u, _, _ in enviados} == {a["endpoint"] for a in vivos}
    assert api.assinaturas_push.obter(vivos[0]["endpoint"]) is None
    assert api.assinaturas_push.obter(outro["endpoint"]) is not None
    resumo = cliente.get("/push/resumo", headers=_assinado(b"")).json()
    assert resumo["campanhas"][0]["removidos"] == 2 and resumo["campanhas"][0]["titulo"] == "Lua cheia hoje"


def test_aviso_recusa_link_de_fora():
    corpo = json.dumps({"titulo": "x", "texto": "y", "url": "https://golpe.com"}).encode()
    assert cliente.post("/push/enviar", content=corpo, headers=_assinado(corpo)).status_code == 422


def test_teste_so_para_um_navegador(rede):
    enviados, _ = rede
    a = _aparelho(5)
    corpo = json.dumps({**a, "boas_vindas": False}).encode()
    cliente.post("/push/inscrever", content=corpo, headers=_assinado(corpo))
    corpo = json.dumps({"titulo": "Teste", "texto": "Oi", "apenas": a["endpoint"]}).encode()
    r = cliente.post("/push/enviar", content=corpo, headers=_assinado(corpo))
    assert r.json()["na_fila"] == 1 and [u for u, _, _ in enviados] == [a["endpoint"]]
    corpo = json.dumps({"titulo": "Teste", "texto": "Oi", "apenas": "https://fcm.googleapis.com/fcm/send/nao-existe"}).encode()
    assert cliente.post("/push/enviar", content=corpo, headers=_assinado(corpo)).status_code == 404


INFO = {
    "lua": {"fase": "Lua Cheia", "signo": "Touro"},
    "reflexao": "O que floresce pede paciência. E mais uma frase.",
    "signos": [
        {"chave": "leao", "nome": "Leão", "simbolo": "♌", "geral": "Dia de brilhar com calma. Depois descanse."},
    ],
}


def test_mensagem_diaria():
    m = push.mensagem_diaria(INFO, "leao", "app")
    assert m["titulo"] == "♌ Leão: seu horóscopo de hoje"
    assert m["texto"] == "Dia de brilhar com calma."
    assert m["url"] == "https://guiaastral.shop/app/?signo=leao&origem=app"
    assert push.mensagem_diaria(INFO, "leao", "site")["url"] == "https://guiaastral.shop/horoscopo/leao/"
    sem = push.mensagem_diaria(INFO, None, "site")
    assert sem["titulo"] == "✨ As energias de hoje"
    assert sem["texto"] == "Lua Cheia em Touro. O que floresce pede paciência."


def test_envio_diario_uma_vez_por_dia(rede, tmp_path, monkeypatch):
    enviados, _ = rede
    from guiaastral.config import Config

    cfg = Config.do_ambiente()
    object.__setattr__(cfg, "pasta_dados", tmp_path)
    banco = push.Assinaturas(cfg)
    chaves = push.ChavesVapid(tmp_path)
    for i, signo in enumerate(("leao", None)):
        a = _aparelho(i)
        banco.salvar(a["endpoint"], a["p256dh"], a["auth"], signo, True, "app")

    class Diario:
        def obter(self, dia):
            return INFO

    dia = date(2026, 12, 12)
    assert push.enviar_diario(cfg, chaves, banco, Diario(), dia) == (2, 0)
    assert push.enviar_diario(cfg, chaves, banco, Diario(), dia) == (0, 0)
    assert len(enviados) == 2
    assert push.enviar_diario(cfg, chaves, banco, Diario(), date(2026, 12, 13)) == (2, 0)
