"""Tiragem de Tarot: 5 cartas sorteadas, com tema escolhido pela pessoa.

Não precisa de data, hora nem cidade de nascimento. A pessoa informa o nome, o tema
(geral, amor, trabalho e dinheiro ou crescimento pessoal) e, se quiser, uma pergunta.

O sorteio é feito a partir de uma semente (o pedido): o mesmo pedido sempre devolve as
mesmas cartas, então reenviar o PDF não muda a leitura. Cartas sempre na posição normal.

O PDF usa textos próprios, na pasta PASTA_TEXTOS/tarot/:

    tarot/introducao/o-que-e-tarot.md, como-ler.md
    tarot/tema/amor.md                      (geral, amor, trabalho, crescimento)
    tarot/posicao/situacao.md               (situacao, desafio, conselho, influencia, tendencia)
    tarot/carta/mago.md                     (significado geral da carta e sua ligação astrológica)
    tarot/carta-tema/mago-amor.md         (a carta olhando para o tema escolhido)
    tarot/sintese/arcanos-muitos.md         (poucos, alguns, muitos)
    tarot/sintese/naipe-copas.md            (bastoes, copas, espadas, ouros, equilibrio)
    tarot/encerramento/despedida.md
"""

from __future__ import annotations

import hashlib
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date

from .baralho import BARALHO, NAIPES, Carta

TEMAS = {
    "geral": "Visão geral da sua vida",
    "amor": "Amor e relacionamentos",
    "trabalho": "Trabalho e dinheiro",
    "crescimento": "Crescimento pessoal",
}

POSICOES = {
    "situacao": ("Situação", "O momento em que você está"),
    "desafio": ("Desafio", "O que pede atenção ou atrapalha"),
    "conselho": ("Conselho", "O caminho que as cartas sugerem"),
    "influencia": ("Influência próxima", "O que está chegando ou pesando por perto"),
    "tendencia": ("Tendência", "Para onde isso aponta, se nada mudar"),
}

MAX_PERGUNTA = 200


class ErroTarot(ValueError):
    pass


@dataclass
class CartaSorteada:
    posicao: str  # chave
    titulo: str
    subtitulo: str
    carta: Carta
    ordem: int


@dataclass
class Tiragem:
    nome: str
    tema: str
    pergunta: str
    cartas: list[CartaSorteada]
    data: date
    n_maiores: int
    naipe_dominante: str | None  # slug do naipe ou None (equilíbrio)

    @property
    def nome_tema(self) -> str:
        return TEMAS[self.tema]

    @property
    def sintese_arcanos(self) -> str:
        return "poucos" if self.n_maiores <= 1 else "alguns" if self.n_maiores <= 3 else "muitos"

    @property
    def sintese_naipe(self) -> str:
        return self.naipe_dominante or "equilibrio"

    @property
    def nome_naipe(self) -> str:
        return NAIPES[self.naipe_dominante][0] if self.naipe_dominante else "equilíbrio"


def limpar_pergunta(pergunta: str | None) -> str:
    return " ".join((pergunta or "").split())[:MAX_PERGUNTA]


def sortear(nome: str, tema: str, pergunta: str | None, semente: str, hoje: date | None = None) -> Tiragem:
    """Sorteia 5 cartas diferentes. A mesma `semente` dá sempre a mesma tiragem."""
    if tema not in TEMAS:
        raise ErroTarot(f"Tema inválido: {tema!r}")
    nome = nome.strip()
    if not nome:
        raise ErroTarot("Informe o nome de quem vai receber a tiragem")
    gerador = random.Random(int.from_bytes(hashlib.sha256(semente.encode("utf-8")).digest(), "big"))
    escolhidas = gerador.sample(BARALHO, len(POSICOES))
    cartas = [
        CartaSorteada(chave, titulo, sub, carta, i + 1)
        for i, ((chave, (titulo, sub)), carta) in enumerate(zip(POSICOES.items(), escolhidas))
    ]
    naipes = Counter(c.carta.naipe for c in cartas if c.carta.naipe)
    dominante = None
    if naipes:
        (naipe, qtd), *resto = naipes.most_common()
        if qtd >= 2 and (not resto or resto[0][1] < qtd):
            dominante = naipe
    return Tiragem(
        nome=nome,
        tema=tema,
        pergunta=limpar_pergunta(pergunta),
        cartas=cartas,
        data=hoje or date.today(),
        n_maiores=sum(1 for c in cartas if c.carta.arcano == "maior"),
        naipe_dominante=dominante,
    )


def chaves_tarot() -> list[str]:
    """Lista completa de textos que o PDF da Tiragem de Tarot pode usar."""
    chaves = [
        "tarot/introducao/o-que-e-tarot",
        "tarot/introducao/como-ler",
        "tarot/encerramento/despedida",
    ]
    chaves += [f"tarot/tema/{t}" for t in TEMAS]
    chaves += [f"tarot/posicao/{p}" for p in POSICOES]
    chaves += [f"tarot/sintese/arcanos-{n}" for n in ("poucos", "alguns", "muitos")]
    chaves += [f"tarot/sintese/naipe-{n}" for n in (*NAIPES, "equilibrio")]
    for c in BARALHO:
        chaves.append(f"tarot/carta/{c.slug}")
        chaves += [f"tarot/carta-tema/{c.slug}-{t}" for t in TEMAS]
    return chaves
