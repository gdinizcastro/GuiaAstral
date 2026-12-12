"""Destaque de um produto da loja no email do horóscopo diário.

Rodízio: cada dia, e para cada signo, aparece um item diferente da lista. O Mapa da Sexualidade
(18+) fica de fora de propósito: o email do horóscopo vai para todo mundo.

Para mudar preços ou textos sem mexer no código, crie o arquivo promos.json na pasta de dados
do serviço (veja docs/INSTALACAO.md): uma lista de objetos com nome, frase, preco, caminho.
"""

from __future__ import annotations

import json
import logging
from datetime import date
from html import escape
from pathlib import Path

log = logging.getLogger("guiaastral.promo")

SITE = "https://guiaastral.shop"

PADRAO: list[dict] = [
    {
        "nome": "Mapa Astral Completo",
        "frase": "Todos os planetas, as casas e os aspectos do seu céu de nascimento, explicados em linguagem simples, num PDF para guardar.",
        "preco": "R$ 89,90",
        "caminho": "/produto/mapa-astral-completo/",
        "simbolo": "☉",
    },
    {
        "nome": "Sinastria Amorosa",
        "frase": "Compare o seu mapa com o de quem você ama e descubra onde a relação flui e onde pede mais cuidado.",
        "preco": "R$ 69,90",
        "caminho": "/produto/sinastria-amorosa/",
        "simbolo": "♡",
    },
    {
        "nome": "Previsões do Ano",
        "frase": "Os trânsitos de Júpiter, Saturno e dos planetas lentos mês a mês, com as fases e os picos do seu ano.",
        "preco": "R$ 79,90",
        "caminho": "/produto/previsoes-do-ano/",
        "simbolo": "☽",
    },
    {
        "nome": "Mapa do Dinheiro",
        "frase": "O que o seu mapa diz sobre prosperidade, trabalho e os caminhos mais favoráveis para o seu dinheiro crescer.",
        "preco": "R$ 79,90",
        "caminho": "/produto/mapa-do-dinheiro/",
        "simbolo": "✦",
    },
    {
        "nome": "Revolução Solar",
        "frase": "O mapa do seu ano de aniversário a aniversário: as áreas em destaque e o tom do seu próximo ciclo.",
        "preco": "R$ 79,90",
        "caminho": "/produto/revolucao-solar/",
        "simbolo": "☀",
    },
    {
        "nome": "Tiragem de Tarot",
        "frase": "Cinco cartas sorteadas só para você, com a leitura de cada posição sobre o tema que você escolher.",
        "preco": "R$ 59,90",
        "caminho": "/produto/tiragem-de-tarot/",
        "simbolo": "✧",
    },
    {
        "nome": "Combo Mapa Astral + Sinastria",
        "frase": "Os dois juntos por um preço especial: o seu céu e o da sua relação.",
        "preco": "R$ 139,90",
        "caminho": "/#combos",
        "simbolo": "❖",
    },
]


def carregar(pasta_dados: Path | None) -> list[dict]:
    """Lista de produtos: promos.json (se existir e for válido) ou o padrão."""
    if pasta_dados:
        arquivo = pasta_dados / "promos.json"
        if arquivo.is_file():
            try:
                itens = json.loads(arquivo.read_text(encoding="utf-8"))
                validos = [i for i in itens if isinstance(i, dict) and i.get("nome") and i.get("caminho")]
                if validos:
                    return validos
            except (OSError, ValueError) as e:
                log.warning("promos.json inválido, usando o padrão: %r", e)
    return PADRAO


def escolher(produtos: list[dict], dia: date, indice_signo: int) -> dict | None:
    if not produtos:
        return None
    return produtos[(dia.toordinal() + indice_signo * 3) % len(produtos)]


def html_promo(produto: dict | None, dia: date) -> str:
    if not produto:
        return ""
    caminho = str(produto["caminho"])
    url = caminho if caminho.startswith("https://") else SITE + caminho
    sep = "&" if "?" in url else "?"
    # utm vem antes do #âncora, se houver
    if "#" in url:
        base, ancora = url.split("#", 1)
        sep = "&" if "?" in base else "?"
        url = f"{base}{sep}utm_source=email&utm_medium=horoscopo&utm_campaign={dia.isoformat()}#{ancora}"
    else:
        url = f"{url}{sep}utm_source=email&utm_medium=horoscopo&utm_campaign={dia.isoformat()}"
    simbolo = escape(str(produto.get("simbolo", "✦")))
    preco = escape(str(produto.get("preco", "")))
    frase = escape(str(produto.get("frase", "")))
    return f"""\
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:6px 0 18px;">
    <tr><td bgcolor="#141C33" style="background:#141C33;border-radius:12px;padding:20px 22px;">
      <p style="margin:0 0 6px;font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#DFB365;">{simbolo} Para você</p>
      <p style="margin:0 0 8px;font-size:19px;font-weight:bold;color:#F6E9D5;">{escape(str(produto["nome"]))}</p>
      <p style="margin:0 0 14px;font-size:14px;line-height:1.5;color:#E4D8C4;">{frase}</p>
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td bgcolor="#DFB365" style="background:#DFB365;border-radius:999px;">
          <a href="{escape(url, quote=True)}" style="display:inline-block;padding:12px 24px;font-size:15px;font-weight:bold;color:#141C33;text-decoration:none;">Quero conhecer{(" · " + preco) if preco else ""}</a>
        </td></tr></table>
    </td></tr>
  </table>"""
