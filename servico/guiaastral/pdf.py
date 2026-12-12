"""Monta o PDF a partir do modelo HTML (pasta modelos/) com o WeasyPrint."""

from __future__ import annotations

import base64
import re
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from markupsafe import escape

from .calculo import Mapa
from .dinheiro import MapaDinheiro
from .dinheiro import chave_casa as chave_casa_dinheiro
from .previsoes import Previsoes, data_curta, data_extenso
from .revolucao import AREAS_CASAS, Revolucao, chave_casa
from .sexualidade import MapaSexualidade
from .sexualidade import chave_casa as chave_casa_sexualidade
from .sinastria import Sinastria
from .baralho import svg_carta
from .tarot import Tiragem
from .textos import Textos, chave_planeta_casa

PASTA_MODELOS = Path(__file__).parent / "modelos"

_ambiente = Environment(
    loader=FileSystemLoader(PASTA_MODELOS),
    autoescape=select_autoescape(["html"]),
)


_DEFINICAO = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);")
_USO = re.compile(r"var\((--[\w-]+)(?:\s*,\s*([^()]*))?\)")


def resolver_variaveis_css(svg: str) -> str:
    """Troca var(--cor) pelos valores reais.

    A roda da Kerykeion usa variáveis CSS, que o WeasyPrint não entende dentro de
    imagens SVG. Sem isso a roda sai em branco no PDF.
    """
    valores = {nome: valor.strip() for nome, valor in _DEFINICAO.findall(svg)}

    def trocar(m: re.Match, profundidade: int = 0) -> str:
        valor = valores.get(m.group(1), m.group(2) or "none")
        if profundidade < 10 and "var(" in valor:
            valor = _USO.sub(lambda m2: trocar(m2, profundidade + 1), valor)
        return valor

    return _USO.sub(trocar, svg)


def _data_uri(conteudo: bytes, tipo: str) -> str:
    return f"data:{tipo};base64,{base64.b64encode(conteudo).decode()}"


def montar_html(mapa: Mapa, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"
    return _ambiente.get_template("mapa.html").render(
        mapa=mapa,
        d=mapa.dados,
        texto=textos,
        chave_planeta_casa=chave_planeta_casa,
        roda=_data_uri(resolver_variaveis_css(mapa.roda_svg).encode("utf-8"), "image/svg+xml"),
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf(mapa: Mapa, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html(mapa, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_sinastria(sinastria: Sinastria, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"

    def texto_pessoa(chave: str, nome: str) -> str | None:
        """Texto com {nome} trocado pelo primeiro nome da pessoa."""
        html = textos(chave)
        return html.replace("{nome}", str(escape(nome))) if html else html

    return _ambiente.get_template("sinastria.html").render(
        s=sinastria,
        m1=sinastria.mapa1,
        m2=sinastria.mapa2,
        texto=textos,
        texto_pessoa=texto_pessoa,
        roda=_data_uri(resolver_variaveis_css(sinastria.roda_svg).encode("utf-8"), "image/svg+xml"),
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf_sinastria(sinastria: Sinastria, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_sinastria(sinastria, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_revolucao(revolucao: Revolucao, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"
    return _ambiente.get_template("revolucao.html").render(
        r=revolucao,
        d=revolucao.dados,
        texto=textos,
        chave_casa=chave_casa,
        areas_casas=AREAS_CASAS,
        roda=_data_uri(resolver_variaveis_css(revolucao.roda_svg).encode("utf-8"), "image/svg+xml"),
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf_revolucao(revolucao: Revolucao, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_revolucao(revolucao, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_previsoes(previsoes: Previsoes, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"

    def texto_clima(mes) -> str | None:
        """Cada clima tem variações; os meses com o mesmo clima recebem textos diferentes."""
        anteriores = sum(1 for m in previsoes.meses[: mes.numero - 1] if m.clima == mes.clima)
        variacao = anteriores % 3 + 1
        return textos(f"previsoes/clima/{mes.clima}-{variacao}")

    return _ambiente.get_template("previsoes.html").render(
        p=previsoes,
        d=previsoes.dados,
        texto=textos,
        texto_clima=texto_clima,
        data_curta=data_curta,
        data_extenso=data_extenso,
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf_previsoes(previsoes: Previsoes, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_previsoes(previsoes, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_dinheiro(dinheiro: MapaDinheiro, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"
    return _ambiente.get_template("dinheiro.html").render(
        m=dinheiro,
        d=dinheiro.dados,
        texto=textos,
        chave_casa=chave_casa_dinheiro,
        roda=_data_uri(resolver_variaveis_css(dinheiro.mapa.roda_svg).encode("utf-8"), "image/svg+xml"),
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf_dinheiro(dinheiro: MapaDinheiro, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_dinheiro(dinheiro, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_sexualidade(sexualidade: MapaSexualidade, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"
    return _ambiente.get_template("sexualidade.html").render(
        m=sexualidade,
        d=sexualidade.dados,
        texto=textos,
        chave_casa=chave_casa_sexualidade,
        roda=_data_uri(resolver_variaveis_css(sexualidade.mapa.roda_svg).encode("utf-8"), "image/svg+xml"),
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=date.today().strftime("%d/%m/%Y"),
    )


def gerar_pdf_sexualidade(sexualidade: MapaSexualidade, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_sexualidade(sexualidade, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()


def montar_html_tarot(tiragem: Tiragem, textos: Textos, pasta_marca: Path) -> str:
    logo = Path(pasta_marca) / "logo.png"
    imagens = {c.carta.slug: _data_uri(svg_carta(c.carta).encode("utf-8"), "image/svg+xml") for c in tiragem.cartas}
    return _ambiente.get_template("tarot.html").render(
        t=tiragem,
        texto=textos,
        imagens=imagens,
        logo=_data_uri(logo.read_bytes(), "image/png") if logo.is_file() else None,
        gerado_em=tiragem.data.strftime("%d/%m/%Y"),
    )


def gerar_pdf_tarot(tiragem: Tiragem, textos: Textos, pasta_marca: Path) -> bytes:
    html = montar_html_tarot(tiragem, textos, pasta_marca)
    return HTML(string=html, base_url=str(PASTA_MODELOS)).write_pdf()
