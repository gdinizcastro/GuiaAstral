from datetime import date

import pytest

from guiaastral.calculo import DadosNascimento, ErroDados
from guiaastral.cidades import Cidade
from guiaastral.pdf import gerar_pdf_revolucao, montar_html_revolucao
from guiaastral.revolucao import calcular_revolucao, chave_casa, chaves_revolucao
from guiaastral.textos import Textos

RECIFE = Cidade(1, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")
SAO_PAULO = Cidade(2, "São Paulo", "SP", "Brasil", -23.55, -46.63, "America/Sao_Paulo")
ANA = DadosNascimento("Ana Souza", date(1990, 5, 21), 8, 15, RECIFE)
ANO = date.today().year


def test_sol_volta_ao_grau_natal():
    r = calcular_revolucao(ANA, ANO, SAO_PAULO)
    assert abs(r.planeta("sun").longitude - r.sol_natal.longitude) < 0.01
    assert r.momento_local.year == ANO and r.momento_local.month == 5
    assert abs(r.momento_local.day - 21) <= 1
    assert r.proximo_aniversario == date(ANO + 1, 5, 21)
    assert all(p.casa for p in r.planetas)
    assert r.avisos, "cidade do aniversário diferente da de nascimento deve gerar aviso"
    assert 1 <= len(r.areas) <= 4 and r.areas[0].intensidade == 100
    assert "<svg" in r.roda_svg


def test_cidade_muda_o_ascendente_mas_nao_o_momento():
    tokyo = Cidade(3, "Tóquio", "", "Japão", 35.68, 139.69, "Asia/Tokyo")
    a = calcular_revolucao(ANA, ANO, SAO_PAULO)
    b = calcular_revolucao(ANA, ANO, tokyo)
    assert a.momento_utc == b.momento_utc
    assert a.ascendente.longitude != pytest.approx(b.ascendente.longitude, abs=1)


def test_mesma_cidade_sem_aviso():
    assert not calcular_revolucao(ANA, ANO, RECIFE).avisos


def test_aniversario_no_comeco_do_ano():
    # Nascida em 1º de janeiro de madrugada: a volta do Sol pode cair em 31/12 do ano anterior
    d = DadosNascimento("Bia", date(1985, 1, 1), 0, 5, SAO_PAULO)
    r = calcular_revolucao(d, ANO, SAO_PAULO)
    assert r.proximo_aniversario == date(ANO + 1, 1, 1)
    assert (date(ANO, 1, 1) - r.momento_local.date()).days in (0, 1)


def test_29_de_fevereiro():
    d = DadosNascimento("Caio", date(1988, 2, 29), 10, 0, SAO_PAULO)
    r = calcular_revolucao(d, 2027, SAO_PAULO)
    assert r.momento_local.month in (2, 3)


def test_exige_hora_e_ano_valido():
    sem_hora = DadosNascimento("Ana", date(1990, 5, 21), None, None, RECIFE)
    with pytest.raises(ErroDados):
        calcular_revolucao(sem_hora, ANO, RECIFE)
    with pytest.raises(ErroDados):
        calcular_revolucao(ANA, ANO + 10, RECIFE)


def test_lista_de_chaves():
    chaves = chaves_revolucao()
    assert len(chaves) == len(set(chaves)) == 4 + 12 * 2 + 12 * 7
    assert chave_casa("sol", 3) in chaves


def test_gera_pdf(tmp_path):
    pasta = tmp_path / "textos"
    (pasta / "revolucao" / "ascendente").mkdir(parents=True)
    r = calcular_revolucao(ANA, ANO, SAO_PAULO)
    (pasta / "revolucao" / "ascendente" / f"{r.ascendente.signo_chave}.md").write_text(
        "Um ano para **brilhar**.", encoding="utf-8"
    )
    textos = Textos(pasta)
    html = montar_html_revolucao(r, textos, tmp_path)
    assert "Um ano para <strong>brilhar</strong>." in html
    assert f"Revolução Solar {ANO}" in html
    assert "São Paulo" in html
    assert gerar_pdf_revolucao(r, textos, tmp_path)[:4] == b"%PDF"
