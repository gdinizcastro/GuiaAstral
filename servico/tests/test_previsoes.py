from datetime import date

import pytest

from guiaastral.calculo import DadosNascimento, ErroDados
from guiaastral.cidades import Cidade
from guiaastral.pdf import gerar_pdf_previsoes, montar_html_previsoes
from guiaastral.previsoes import (
    LENTOS,
    _desvio,
    _longitude,
    _jd,
    calcular_previsoes,
    chaves_previsoes,
)
from guiaastral.textos import Textos

RECIFE = Cidade(1, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")
ANA = DadosNascimento("Ana Souza", date(1990, 5, 21), 8, 15, RECIFE)
ANA_SEM_HORA = DadosNascimento("Ana Souza", date(1990, 5, 21), None, None, RECIFE)
ANO = date.today().year


def test_transitos_dentro_do_ano_e_picos_exatos():
    p = calcular_previsoes(ANA, ANO)
    assert p.transitos, "num ano inteiro sempre há algum trânsito dos lentos"
    pontos = {"sun": p.mapa.planeta("sun").longitude, "venus": p.mapa.planeta("venus").longitude}
    for t in p.transitos:
        for per in t.periodos:
            assert date(ANO, 1, 1) <= per.inicio <= per.fim <= date(ANO, 12, 31)
            for pico in per.picos:
                assert per.inicio <= pico <= per.fim
        if t.ponto in pontos:
            angulo = {"conjunção": 0, "sextil": 60, "quadratura": 90, "trígono": 120, "oposição": 180}[t.aspecto]
            for pico in t.picos:
                lon, _ = _longitude(_jd(pico), LENTOS[t.lento][3])
                assert abs(_desvio(lon, pontos[t.ponto], angulo)) < 0.6
    assert 1 <= len(p.grandes) <= 4
    assert p.grandes == sorted(p.grandes, key=lambda t: -t.peso)


def test_casas_cobrem_o_ano_todo():
    p = calcular_previsoes(ANA, ANO)
    for planeta in ("jupiter", "saturn"):
        passagens = p.casas[planeta]
        assert passagens[0].inicio == date(ANO, 1, 1)
        assert passagens[-1].fim == date(ANO, 12, 31)
        for a, b in zip(passagens, passagens[1:]):
            assert (b.inicio - a.fim).days == 1
            assert a.casa != b.casa


def test_meses_e_mercurio_retrogrado():
    p = calcular_previsoes(ANA, ANO)
    assert [m.numero for m in p.meses] == list(range(1, 13))
    assert 2 <= len(p.retrogrados) <= 4  # Mercúrio fica retrógrado 3 ou 4 vezes por ano
    assert all(m.clima in ("oportunidades", "ajustes", "transformacao", "tranquilo") for m in p.meses)


def test_sem_hora_sem_lua_angulos_e_casas():
    p = calcular_previsoes(ANA_SEM_HORA, ANO)
    assert not p.casas and p.avisos
    assert not {t.ponto for t in p.transitos} & {"moon", "ascendant", "medium_coeli"}


def test_ano_fora_do_intervalo():
    with pytest.raises(ErroDados):
        calcular_previsoes(ANA, ANO + 5)


def test_chaves_e_pdf(tmp_path):
    chaves = chaves_previsoes()
    assert len(chaves) == len(set(chaves)) == 145
    p = calcular_previsoes(ANA, ANO)
    textos = Textos(tmp_path, mostrar_faltantes=True)
    html = montar_html_previsoes(p, textos, tmp_path)
    assert "Previsões do Ano" in html and "Mês a mês" in html
    assert set(textos.faltantes) <= set(chaves)
    assert gerar_pdf_previsoes(p, Textos(tmp_path), tmp_path).startswith(b"%PDF")
