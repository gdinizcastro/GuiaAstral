"""Textos de interpretação.

Os textos ficam FORA deste repositório público, numa pasta do servidor
(variável PASTA_TEXTOS). Cada bloco é um arquivo Markdown:

    PASTA_TEXTOS/
      introducao/o-que-e-mapa-astral.md
      planeta-signo/sol-aries.md        (planeta-signo)
      planeta-casa/lua-casa-07.md       (planeta-casa-NN)
      ascendente/leao.md
      aspecto/sol-trigono-lua.md        (planeta1-aspecto-planeta2, na ordem Sol, Lua, Mercúrio...)
      encerramento/despedida.md
      resumo/sol-aries.md               (opcional: texto curto do mapa grátis)

O mapa grátis usa o primeiro parágrafo do texto completo (ex.: planeta-signo/sol-aries).
Para escrever um resumo diferente, crie o arquivo em resumo/ com a mesma chave
(ex.: resumo/planeta-signo/sol-aries.md).

A pasta textos_exemplo/ do repositório mostra o formato com alguns exemplos.
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown

_ENFASE = re.compile(r"(\*\*|__|\*|_)(.+?)\1")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def primeiro_paragrafo(texto_md: str) -> str:
    """Primeiro parágrafo de um texto Markdown, sem formatação (texto puro)."""
    for bloco in re.split(r"\n\s*\n", texto_md.strip()):
        bloco = " ".join(linha.strip() for linha in bloco.splitlines()).strip()
        if bloco and not bloco.startswith("#"):
            bloco = _LINK.sub(r"\1", bloco)
            return _ENFASE.sub(r"\2", bloco)
    return ""


class Textos:
    def __init__(self, pasta: Path, mostrar_faltantes: bool = False):
        self.pasta = Path(pasta)
        self.mostrar_faltantes = mostrar_faltantes
        self.faltantes: list[str] = []
        self._cache: dict[str, str | None] = {}

    def __call__(self, chave: str) -> str | None:
        """HTML do bloco `chave` (ex.: "planeta-signo/sol-aries"), ou None se não existir."""
        if chave not in self._cache:
            arquivo = self.pasta / f"{chave}.md"
            if arquivo.is_file():
                self._cache[chave] = markdown.markdown(arquivo.read_text(encoding="utf-8"))
            else:
                self._cache[chave] = None
                self.faltantes.append(chave)
        html = self._cache[chave]
        if html is None and self.mostrar_faltantes:
            return f'<p class="faltando">Texto ainda não escrito: <code>{chave}</code></p>'
        return html

    def resumo(self, chave: str) -> str | None:
        """Texto curto (puro, sem HTML) para o mapa grátis.

        Usa resumo/<chave>.md se existir; senão, o primeiro parágrafo de <chave>.md.
        """
        for arquivo, inteiro in ((self.pasta / "resumo" / f"{chave}.md", True), (self.pasta / f"{chave}.md", False)):
            if arquivo.is_file():
                conteudo = arquivo.read_text(encoding="utf-8")
                if inteiro:
                    return " ".join(primeiro_paragrafo(b) for b in re.split(r"\n\s*\n", conteudo) if b.strip())
                return primeiro_paragrafo(conteudo) or None
        self.faltantes.append(chave)
        return None


def chave_planeta_casa(chave_planeta: str, casa: int) -> str:
    return f"planeta-casa/{chave_planeta}-casa-{casa:02d}"


def todas_as_chaves() -> list[str]:
    """Lista completa de blocos que o PDF pode usar (útil para saber o que falta escrever)."""
    from .traducoes import ASPECTOS, PLANETAS, PLANETAS_PESSOAIS, SIGNOS

    chaves = [
        "introducao/o-que-e-mapa-astral",
        "introducao/como-ler",
        "introducao/elementos",
        "introducao/modalidades",
        "introducao/tres-pilares",
        "introducao/planetas",
        "introducao/casas",
        "introducao/aspectos",
        "encerramento/despedida",
    ]
    signos = [s[1] for s in SIGNOS.values()]
    planetas = list(PLANETAS.items())
    for _, (_, chave, _) in planetas:
        chaves += [f"planeta-signo/{chave}-{s}" for s in signos]
    for _, (_, chave, _) in planetas:
        chaves += [chave_planeta_casa(chave, casa) for casa in range(1, 13)]
    chaves += [f"ascendente/{s}" for s in signos]
    for i, (attr1, (_, c1, _)) in enumerate(planetas):
        for attr2, (_, c2, _) in planetas[i + 1 :]:
            if attr1 in PLANETAS_PESSOAIS or attr2 in PLANETAS_PESSOAIS:
                chaves += [f"aspecto/{c1}-{a[1]}-{c2}" for a in ASPECTOS.values()]
    return chaves
