from datetime import date

import pytest

from guiaastral.calculo import DadosNascimento, ErroDados
from guiaastral.cidades import Cidade
from guiaastral.pdf import gerar_pdf_sexualidade, montar_html_sexualidade
from guiaastral.sexualidade import (
    INGREDIENTES,
    aspecto_maior,
    calcular_sexualidade,
    chaves_sexualidade,
    maior_de_idade,
    tom_venus_marte,
)
from guiaastral.textos import Textos

RECIFE = Cidade(1, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")
ANA = DadosNascimento("Ana Souza", date(1990, 5, 21), 8, 15, RECIFE)


def test_pontos_da_intimidade():
    m = calcular_sexualidade(ANA)
    assert set(m.cuspides) == {5, 7, 8, 12}
    assert 1 <= m.lilith.casa <= 12 and m.lilith.signo
    assert m.venus_marte in ("conjuncao", "harmonia", "tensao", "independentes")
    assert m.venus_marte == tom_venus_marte(m.planeta("venus"), m.planeta("mars"))
    assert sorted(i.nome for i in m.ingredientes) == sorted(INGREDIENTES)
    assert m.ingredientes[0].intensidade == 100
    assert all(35 <= i.intensidade <= 100 for i in m.ingredientes)
    assert m.perfil in ("fogo", "terra", "ar", "agua")
    assert abs(sum(m.elementos.values()) - 100) <= 2


def test_lilith_media():
    # Lilith média em 21/05/1990: cerca de 22° de Escorpião (conferido com efemérides)
    m = calcular_sexualidade(ANA)
    assert m.lilith.signo_chave == "escorpiao"
    assert m.lilith.longitude == pytest.approx(232.1, abs=0.5)


def test_aspectos():
    assert aspecto_maior(10, 15, 8) == 0
    assert aspecto_maior(350, 112, 8) == 120
    assert aspecto_maior(0, 185, 8) == 180
    assert aspecto_maior(0, 40, 8) is None


def test_precisa_da_hora_e_de_maioridade():
    sem_hora = DadosNascimento("Ana", date(1990, 5, 21), None, None, RECIFE)
    with pytest.raises(ErroDados):
        calcular_sexualidade(sem_hora)
    jovem = DadosNascimento("Bia", date(date.today().year - 10, 1, 1), 10, 0, RECIFE)
    with pytest.raises(ErroDados):
        calcular_sexualidade(jovem)
    assert maior_de_idade(date(2000, 6, 10), hoje=date(2018, 6, 10))
    assert not maior_de_idade(date(2000, 6, 11), hoje=date(2018, 6, 10))


def test_chaves_unicas():
    chaves = chaves_sexualidade()
    assert len(chaves) == len(set(chaves)) == 120


def test_pdf(tmp_path):
    m = calcular_sexualidade(ANA)
    textos = Textos(tmp_path, mostrar_faltantes=True)
    html = montar_html_sexualidade(m, textos, tmp_path)
    assert "Mapa da Sexualidade" in html and "maiores de 18 anos" in html
    assert set(textos.faltantes) <= set(chaves_sexualidade())
    assert gerar_pdf_sexualidade(m, textos, tmp_path)[:4] == b"%PDF"
