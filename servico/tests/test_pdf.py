from datetime import date
from pathlib import Path

from guiaastral.calculo import DadosNascimento, calcular_mapa
from guiaastral.cidades import Cidade
from guiaastral.pdf import gerar_pdf, resolver_variaveis_css
from guiaastral.textos import Textos, todas_as_chaves

EXEMPLOS = Path(__file__).resolve().parents[2] / "textos_exemplo"
CIDADE = Cidade(0, "Recife", "PE", "Brasil", -8.05, -34.9, "America/Recife")


def test_gera_pdf(tmp_path):
    mapa = calcular_mapa(DadosNascimento("Ana", date(1990, 5, 21), 8, 15, CIDADE))
    textos = Textos(EXEMPLOS)
    pdf = gerar_pdf(mapa, textos, tmp_path)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 20_000
    assert "planeta-signo/sol-gemeos" in textos.faltantes


def test_resolver_variaveis_css():
    svg = "<style>:root{--a: #fff; --b: var(--a);}</style><path fill='var(--b)' stroke='var(--x, red)'/>"
    resultado = resolver_variaveis_css(svg)
    assert "fill='#fff'" in resultado
    assert "stroke='red'" in resultado


def test_lista_de_chaves_bate_com_exemplos():
    chaves = set(todas_as_chaves())
    for arquivo in EXEMPLOS.rglob("*.md"):
        if arquivo.name == "LEIA-ME.md" or arquivo.relative_to(EXEMPLOS).parts[0] == "diario":
            continue  # diario/ são os bancos do horóscopo, não textos do PDF
        chave = arquivo.relative_to(EXEMPLOS).with_suffix("").as_posix()
        assert chave in chaves, chave
