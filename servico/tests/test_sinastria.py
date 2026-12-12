from datetime import date
from pathlib import Path

from guiaastral.calculo import DadosNascimento
from guiaastral.cidades import Cidade
from guiaastral.pdf import gerar_pdf_sinastria, montar_html_sinastria
from guiaastral.sinastria import (
    ASPECTOS_SINASTRIA,
    PLANETAS_SINASTRIA,
    calcular_sinastria,
    chave_elementos,
    chaves_sinastria,
)
from guiaastral.textos import Textos

RECIFE = Cidade(0, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")
BH = Cidade(0, "Belo Horizonte", "MG", "Brasil", -19.92, -43.94, "America/Sao_Paulo")
ANA = DadosNascimento("Ana Souza", date(1990, 5, 21), 8, 15, RECIFE)
BRUNO = DadosNascimento("Bruno Lima", date(1988, 11, 2), 22, 40, BH)


def test_calcula_encontros_e_areas():
    s = calcular_sinastria(ANA, BRUNO)
    assert s.nome1 == "Ana" and s.nome2 == "Bruno"
    assert s.encontros, "deveria haver encontros entre os mapas"
    chaves = set(chaves_sinastria())
    for e in s.encontros:
        assert e.chave in chaves, e.chave
        for c in e.contatos:
            assert c.orbe <= ASPECTOS_SINASTRIA[c.tipo][2]
    assert len(s.areas) == 4 and all(35 <= a.nota <= 96 for a in s.areas)
    assert s.chave_sol in chaves and s.chave_lua in chaves
    assert "<svg" in s.roda_svg


def test_sem_hora_ignora_a_lua_e_avisa():
    sem_hora = DadosNascimento("Bruno", date(1988, 11, 2), None, None, BH)
    s = calcular_sinastria(ANA, sem_hora)
    assert s.avisos
    for e in s.encontros:
        for c in e.contatos:
            assert c.planeta_b.atributo != "moon"


def test_chave_elementos_em_ordem():
    assert chave_elementos("sol", "Água", "Fogo") == "sinastria/elementos/sol-fogo-agua"
    assert chave_elementos("lua", "Ar", "Ar") == "sinastria/elementos/lua-ar-ar"


def test_lista_de_chaves():
    chaves = chaves_sinastria()
    assert len(chaves) == len(set(chaves))
    n = len(PLANETAS_SINASTRIA)
    pares = n * (n + 1) // 2 - 3
    assert len([c for c in chaves if "/aspecto/" in c]) == pares * 3
    assert len([c for c in chaves if "/elementos/" in c]) == 20


def test_gera_pdf_com_nome_nos_textos(tmp_path):
    pasta = tmp_path / "textos"
    s = calcular_sinastria(ANA, BRUNO)
    venus = s.mapa1.planeta("venus").signo_chave
    (pasta / "sinastria" / "venus").mkdir(parents=True)
    (pasta / "sinastria" / "venus" / f"{venus}.md").write_text("{nome} ama <assim>.", encoding="utf-8")
    textos = Textos(pasta)
    html = montar_html_sinastria(s, textos, tmp_path)
    assert "Ana ama" in html
    pdf = gerar_pdf_sinastria(s, Textos(pasta), tmp_path)
    assert pdf.startswith(b"%PDF") and len(pdf) > 20_000


def test_fila_gera_e_envia_sinastria(tmp_path, monkeypatch):
    from guiaastral import pedidos
    from guiaastral.config import Config

    enviados = []
    monkeypatch.setattr(pedidos, "enviar_email", lambda *a, **k: enviados.append((a, k)))
    from dataclasses import replace

    config = replace(Config.do_ambiente(), pasta_dados=tmp_path)
    fila = pedidos.Fila(config)
    cidade = {"nome": "Recife", "lat": -8.05, "lng": -34.9, "fuso": "America/Recife"}
    fila.adicionar("9-1", {
        "produto": "sinastria", "nome": "Ana Souza", "email": "ana@example.com",
        "data_nascimento": "1990-05-21", "hora_nascimento": "08:15", "cidade": cidade,
        "pessoa2": {"nome": "Bruno Lima", "data_nascimento": "1988-11-02", "hora_nascimento": None, "cidade": cidade},
    })
    fila.processar("9-1")
    assert fila.obter("9-1").estado == "enviado", fila.obter("9-1").erro
    args, kwargs = enviados[0]
    assert "Sinastria de Ana e Bruno" in args[3]
    assert kwargs["anexo"][0] == "Sinastria - Ana e Bruno.pdf"


def test_emails_de_entrega_com_logo():
    from guiaastral.email_brevo import html_email_cliente, html_email_sinastria

    url = "https://servico.guiaastral.shop/marca/logo.png"
    for html in (html_email_sinastria("Ana Souza", "Ana e Bruno", url), html_email_cliente("Ana", "Ana", url)):
        assert "#17103E" in html and url in html
    assert "#17103E" not in html_email_sinastria("Ana", "Ana e Bruno")
