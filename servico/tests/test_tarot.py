from datetime import date

import pytest

from guiaastral.baralho import BARALHO, NAIPES, svg_carta
from guiaastral.pdf import gerar_pdf_tarot, montar_html_tarot
from guiaastral.tarot import ErroTarot, POSICOES, TEMAS, chaves_tarot, sortear
from guiaastral.textos import Textos


def test_baralho_tem_78_cartas_unicas():
    assert len(BARALHO) == 78
    assert len({c.slug for c in BARALHO}) == 78
    assert sum(1 for c in BARALHO if c.arcano == "maior") == 22
    for naipe in NAIPES:
        assert sum(1 for c in BARALHO if c.naipe == naipe) == 14


def test_todas_as_cartas_geram_svg():
    for c in BARALHO:
        svg = svg_carta(c)
        assert svg.startswith("<svg") and c.nome.upper() in svg


def test_sorteio_e_deterministico_e_sem_repeticao():
    a = sortear("Ana", "amor", "Pergunta?", "pedido-1", date(2026, 12, 12))
    b = sortear("Ana", "amor", "Pergunta?", "pedido-1", date(2026, 12, 12))
    c = sortear("Ana", "amor", "Pergunta?", "pedido-2", date(2026, 12, 12))
    assert [x.carta.slug for x in a.cartas] == [x.carta.slug for x in b.cartas]
    assert [x.carta.slug for x in a.cartas] != [x.carta.slug for x in c.cartas]
    assert len(a.cartas) == len(POSICOES) == len({x.carta.slug for x in a.cartas})


def test_sorteio_valida_entrada():
    with pytest.raises(ErroTarot):
        sortear("Ana", "futebol", None, "x")
    with pytest.raises(ErroTarot):
        sortear("  ", "amor", None, "x")
    assert len(sortear("Ana", "geral", "a" * 500, "x").pergunta) == 200


def test_chaves_de_texto():
    chaves = chaves_tarot()
    assert len(chaves) == len(set(chaves)) == 3 + len(TEMAS) + 5 + 3 + 5 + 78 * 5


def test_pdf_sem_textos_e_com_pergunta(tmp_path):
    t = sortear("Ana Souza", "trabalho", "Devo mudar de emprego?", "pedido-9")
    textos = Textos(tmp_path, mostrar_faltantes=True)
    html = montar_html_tarot(t, textos, tmp_path)
    assert "Devo mudar de emprego?" in html and t.cartas[0].carta.nome in html
    assert gerar_pdf_tarot(t, Textos(tmp_path), tmp_path).startswith(b"%PDF")


def test_fila_processa_pedido_de_tarot(tmp_path, monkeypatch):
    from guiaastral import pedidos
    from guiaastral.config import Config

    enviados = []
    monkeypatch.setattr(pedidos, "enviar_email", lambda *a, **k: enviados.append((a, k)) or "id")
    monkeypatch.setenv("PASTA_DADOS", str(tmp_path / "dados"))
    monkeypatch.setenv("PASTA_TEXTOS", str(tmp_path / "textos"))
    monkeypatch.setenv("PASTA_MARCA", str(tmp_path / "marca"))
    monkeypatch.setenv("SEGREDO_WEBHOOK", "s")
    fila = pedidos.Fila(Config.do_ambiente())
    dados = {"produto": "tarot", "nome": "Ana", "email": "ana@example.com", "tema_tarot": "geral", "pergunta_tarot": None}
    fila.adicionar("9001", dados)
    fila.processar("9001")
    assert fila.obter("9001").estado == "enviado"
    (args, kwargs) = enviados[0]
    assert args[3].startswith("A Tiragem de Tarot de Ana") and kwargs["anexo"][0].startswith("Tiragem de Tarot")
