from datetime import date

import pytest

from guiaastral.calculo import DadosNascimento, ErroDados, calcular_mapa
from guiaastral.cidades import Cidade

SAO_PAULO = Cidade(3448439, "São Paulo", "São Paulo", "Brasil", -23.5475, -46.6361, "America/Sao_Paulo")


def test_mapa_com_hora():
    mapa = calcular_mapa(DadosNascimento("Teste", date(1985, 2, 10), 14, 30, SAO_PAULO))
    assert mapa.planeta("sun").signo == "Aquário"
    assert mapa.planeta("moon").signo == "Escorpião"
    assert mapa.ascendente.signo == "Gêmeos"
    assert all(p.casa for p in mapa.planetas)
    assert sum(mapa.elementos.values()) in (99, 100, 101)
    assert "<svg" in mapa.roda_svg
    assert all(a.chave.count("-") == 2 for a in mapa.aspectos)


def test_mapa_sem_hora_nao_tem_ascendente_nem_casas():
    mapa = calcular_mapa(DadosNascimento("Teste", date(1992, 8, 3), None, None, SAO_PAULO))
    assert mapa.ascendente is None
    assert all(p.casa is None for p in mapa.planetas)
    assert not any("moon" in (a.planeta1.atributo, a.planeta2.atributo) for a in mapa.aspectos)
    assert mapa.avisos


def test_lua_trocando_de_signo_no_dia():
    # Em 02/01/2000 a Lua passou de Escorpião para Sagitário
    mapa = calcular_mapa(DadosNascimento("Teste", date(2000, 1, 2), None, None, SAO_PAULO))
    assert {mapa.planeta("moon").signo, mapa.lua_alternativa[0]} == {"Escorpião", "Sagitário"}
    assert len(mapa.avisos) == 2


def test_horario_de_verao_antigo():
    # Jan/1990 tinha horário de verão em São Paulo (UTC-2); fev/1985 não tinha (UTC-3)
    from kerykeion import AstrologicalSubjectFactory

    def utc(ano, mes, dia):
        return AstrologicalSubjectFactory.from_birth_data(
            "x", ano, mes, dia, 14, 30, lng=-46.6, lat=-23.5, tz_str="America/Sao_Paulo",
            online=False, suppress_geonames_warning=True,
        ).iso_formatted_utc_datetime

    assert utc(1990, 1, 10).startswith("1990-01-10T16:30")
    assert utc(1985, 2, 10).startswith("1985-02-10T17:30")


@pytest.mark.parametrize(
    "hora,minuto,data",
    [(25, 0, date(1990, 1, 1)), (10, None, date(1990, 1, 1)), (10, 0, date(1800, 1, 1))],
)
def test_dados_invalidos(hora, minuto, data):
    with pytest.raises(ErroDados):
        DadosNascimento("Teste", data, hora, minuto, SAO_PAULO)
