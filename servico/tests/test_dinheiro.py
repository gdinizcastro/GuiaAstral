from datetime import date

import pytest

from guiaastral.calculo import DadosNascimento, ErroDados
from guiaastral.cidades import Cidade
from guiaastral.dinheiro import REGENTES, calcular_dinheiro, chaves_dinheiro
from guiaastral.pdf import gerar_pdf_dinheiro, montar_html_dinheiro
from guiaastral.textos import Textos

RECIFE = Cidade(1, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")
ANA = DadosNascimento("Ana Souza", date(1990, 5, 21), 8, 15, RECIFE)


def test_pontos_do_dinheiro():
    m = calcular_dinheiro(ANA)
    assert set(m.cuspides) == {2, 6, 8, 10}
    assert m.regente_casa2.atributo == REGENTES[m.cuspides[2].signo_chave]
    assert all(p.casa == 2 for p in m.planetas_casa2)
    assert 1 <= m.fortuna.casa <= 12
    assert len(m.caminhos) == 4 and m.caminhos[0].intensidade == 100
    assert all(35 <= c.intensidade <= 100 for c in m.caminhos)
    assert m.perfil in ("fogo", "terra", "ar", "agua")
    assert abs(sum(m.elementos.values()) - 100) <= 2


def test_parte_da_fortuna_diurna():
    # Sol acima do horizonte (casa 11): Fortuna = Ascendente + Lua - Sol
    m = calcular_dinheiro(ANA)
    mapa = m.mapa
    asc, lua, sol = (mapa.sujeito.ascendant.abs_pos, mapa.planeta("moon").longitude, mapa.planeta("sun").longitude)
    assert m.fortuna.longitude == pytest.approx((asc + lua - sol) % 360, abs=0.05)


def test_precisa_da_hora():
    sem_hora = DadosNascimento("Ana", date(1990, 5, 21), None, None, RECIFE)
    with pytest.raises(ErroDados):
        calcular_dinheiro(sem_hora)


def test_chaves_unicas():
    chaves = chaves_dinheiro()
    assert len(chaves) == len(set(chaves)) == 126


def test_pdf(tmp_path):
    m = calcular_dinheiro(ANA)
    textos = Textos(tmp_path, mostrar_faltantes=True)
    html = montar_html_dinheiro(m, textos, tmp_path)
    assert "Mapa do Dinheiro" in html and "não é aconselhamento financeiro" in html.lower()
    assert set(textos.faltantes) <= set(chaves_dinheiro())
    assert gerar_pdf_dinheiro(m, textos, tmp_path)[:4] == b"%PDF"
