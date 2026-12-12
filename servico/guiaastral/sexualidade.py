"""Mapa da Sexualidade: uma leitura do mapa natal sobre afeto, desejo e intimidade.

Olha para Vênus (como a pessoa ama e o que a atrai), Marte (como deseja e toma
iniciativa), a Lua (o que precisa para se entregar), a relação entre Vênus e Marte,
as casas 5, 7, 8 e 12, Plutão e a Lua Negra (Lilith média). Precisa da hora de
nascimento: sem ela não há casas, e metade da leitura perde o sentido.

É uma leitura simbólica, para autoconhecimento, com conteúdo adulto (18+) tratado de
forma elegante e não explícita. Não rotula orientação sexual nem identidade, não
promete resultados e não substitui orientação profissional de saúde (o PDF diz isso).

O PDF usa textos próprios, na pasta PASTA_TEXTOS/sexualidade/:

    sexualidade/introducao/o-que-e-mapa-da-sexualidade.md, como-ler.md, ingredientes.md
    sexualidade/perfil/agua.md             (o estilo geral: fogo, terra, ar, agua)
    sexualidade/venus-signo/libra.md       (como você ama e o que te atrai)
    sexualidade/marte-signo/aries.md       (como você deseja e toma iniciativa)
    sexualidade/lua-signo/cancer.md        (o que você precisa para se entregar)
    sexualidade/venus-marte/harmonia.md    (conjuncao, harmonia, tensao, independentes)
    sexualidade/casa5-signo/leao.md        (prazer, romance e sedução)
    sexualidade/casa7-signo/libra.md       (o que você busca em quem está ao seu lado)
    sexualidade/casa8-signo/escorpiao.md   (intimidade profunda e entrega)
    sexualidade/casa12-signo/peixes.md     (fantasias, imaginação e o que fica em segredo)
    sexualidade/plutao-casa/casa-08.md     (onde mora a sua intensidade)
    sexualidade/lilith-signo/escorpiao.md  (o desejo autêntico, que não se dobra)
    sexualidade/encerramento/despedida.md
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .calculo import DadosNascimento, ErroDados, Mapa, Posicao, _posicao, _sujeito, calcular_mapa
from .traducoes import SIGNOS, formatar_grau

ELEMENTOS = {"Fogo": "fogo", "Terra": "terra", "Ar": "ar", "Água": "agua"}
NOMES_PERFIL = {
    "fogo": "Perfil Fogo: a chama que se acende rápido",
    "terra": "Perfil Terra: o prazer que mora nos sentidos",
    "ar": "Perfil Ar: a sedução que começa nas palavras",
    "agua": "Perfil Água: a entrega que nasce da emoção",
}

# Como Vênus e Marte conversam (tom do aspecto entre os dois)
NOMES_VENUS_MARTE = {
    "conjuncao": "Vênus e Marte juntos: amor e desejo falam a mesma língua",
    "harmonia": "Vênus e Marte em harmonia: carinho e paixão se ajudam",
    "tensao": "Vênus e Marte em tensão: uma faísca que pede equilíbrio",
    "independentes": "Vênus e Marte independentes: duas forças com vida própria",
}

# Os quatro ingredientes da intimidade
INGREDIENTES = ("Romance e carinho", "Paixão e iniciativa", "Conexão emocional", "Intensidade e entrega")

# Signos em que cada planeta se sente em casa (domicílio ou exaltação)
FORTE = {
    "venus": ("touro", "libra", "peixes"),
    "mars": ("aries", "escorpiao", "capricornio"),
    "moon": ("cancer", "touro"),
}

PESO_PLANETA = {
    "sun": 2.0, "moon": 2.0, "mercury": 1.0, "venus": 2.5, "mars": 2.5,
    "jupiter": 1.5, "saturn": 1.0, "uranus": 1.0, "neptune": 1.0, "pluto": 1.5,
}

ORBE_VENUS_MARTE = 8.0
ORBE_PLUTAO = 6.0
ASPECTOS_MAIORES = (0, 60, 90, 120, 180)


@dataclass
class Cuspide:
    casa: int
    signo: str
    signo_chave: str
    signo_simbolo: str
    elemento: str
    grau: str


@dataclass
class Ingrediente:
    nome: str
    intensidade: int  # 35 a 100, em relação ao ingrediente mais forte


@dataclass
class MapaSexualidade:
    mapa: Mapa
    cuspides: dict[int, Cuspide]  # casas 5, 7, 8 e 12
    lilith: Posicao
    venus_marte: str  # conjuncao, harmonia, tensao, independentes
    plutao_toca: list[Posicao]  # Vênus, Marte e Lua que fazem aspecto com Plutão
    ingredientes: list[Ingrediente]  # do mais forte para o mais fraco
    perfil: str  # chave do elemento: fogo, terra, ar, agua
    elementos: dict[str, int]  # porcentagens nos pontos ligados à intimidade

    @property
    def dados(self) -> DadosNascimento:
        return self.mapa.dados

    def planeta(self, atributo: str) -> Posicao:
        return self.mapa.planeta(atributo)

    @property
    def nome_perfil(self) -> str:
        return NOMES_PERFIL[self.perfil]

    @property
    def nome_venus_marte(self) -> str:
        return NOMES_VENUS_MARTE[self.venus_marte]


def maior_de_idade(nascimento: date, hoje: date | None = None) -> bool:
    """A pessoa do mapa já fez 18 anos? (conteúdo adulto)"""
    hoje = hoje or date.today()
    idade = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
    return idade >= 18


def chave_casa(grupo: str, casa: int) -> str:
    return f"sexualidade/{grupo}/casa-{casa:02d}"


def distancia(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return 360 - d if d > 180 else d


def aspecto_maior(a: float, b: float, orbe: float) -> int | None:
    """Ângulo do aspecto maior (0, 60, 90, 120, 180) entre duas longitudes, ou None."""
    d = distancia(a, b)
    for angulo in ASPECTOS_MAIORES:
        if abs(d - angulo) <= orbe:
            return angulo
    return None


def tom_venus_marte(venus: Posicao, marte: Posicao) -> str:
    angulo = aspecto_maior(venus.longitude, marte.longitude, ORBE_VENUS_MARTE)
    if angulo == 0:
        return "conjuncao"
    if angulo in (60, 120):
        return "harmonia"
    if angulo in (90, 180):
        return "tensao"
    return "independentes"


def _cuspide(casa: int, ponto) -> Cuspide:
    nome, chave, elemento, _, simbolo = SIGNOS[ponto.sign]
    return Cuspide(casa, nome, chave, simbolo, elemento, formatar_grau(ponto.position))


def _ingredientes(mapa: Mapa, lilith: Posicao, venus_marte: str, plutao_toca: list[Posicao]) -> list[Ingrediente]:
    venus, marte, lua = mapa.planeta("venus"), mapa.planeta("mars"), mapa.planeta("moon")

    def nas_casas(casas: tuple[int, ...]) -> float:
        return sum(PESO_PLANETA[p.atributo] for p in mapa.planetas if p.casa in casas)

    def no_elemento(elemento: str) -> float:
        pessoais = ("sun", "moon", "mercury", "venus", "mars")
        return sum(1.0 for p in mapa.planetas if p.atributo in pessoais and p.elemento == elemento)

    pontos = {
        "Romance e carinho": 1.0 + nas_casas((5, 7)) * 0.6
        + (1.5 if venus.signo_chave in FORTE["venus"] else 0)
        + (1.0 if venus.casa in (1, 4, 5, 7, 10) else 0),
        "Paixão e iniciativa": 1.0 + no_elemento("Fogo")
        + (1.5 if marte.signo_chave in FORTE["mars"] else 0)
        + (1.5 if marte.casa in (1, 5, 8) else 0)
        + (1.0 if venus_marte in ("conjuncao", "tensao") else 0),
        "Conexão emocional": 1.0 + no_elemento("Água")
        + (1.5 if lua.signo_chave in FORTE["moon"] else 0)
        + (1.0 if lua.casa in (4, 5, 7, 8) else 0)
        + (1.0 if aspecto_maior(lua.longitude, venus.longitude, ORBE_PLUTAO) is not None else 0),
        "Intensidade e entrega": 1.0 + nas_casas((8, 12)) * 0.6
        + 1.5 * len(plutao_toca)
        + (1.0 if lilith.casa in (1, 5, 7, 8) else 0),
    }
    maximo = max(pontos.values())
    ordem = sorted(INGREDIENTES, key=lambda n: (-pontos[n], INGREDIENTES.index(n)))
    return [Ingrediente(n, max(35, int(round(pontos[n] * 100 / maximo)))) for n in ordem]


def _perfil(mapa: Mapa, cuspides: dict[int, Cuspide], lilith: Posicao) -> tuple[str, dict[str, int]]:
    pesos = [
        (mapa.planeta("venus").elemento, 2.0),
        (mapa.planeta("mars").elemento, 2.0),
        (mapa.planeta("moon").elemento, 1.5),
        (cuspides[5].elemento, 1.0),
        (cuspides[8].elemento, 1.0),
        (lilith.elemento, 1.0),
        (mapa.ascendente.elemento, 1.0),
    ]
    soma = {e: 0.0 for e in ELEMENTOS}
    for elemento, peso in pesos:
        soma[elemento] += peso
    total = sum(soma.values())
    porcentagens = {e: round(v * 100 / total) for e, v in soma.items()}
    # Empate: vale o elemento de Vênus, depois o de Marte, depois a ordem Fogo, Terra, Ar, Água
    venus, marte = mapa.planeta("venus").elemento, mapa.planeta("mars").elemento
    vencedor = max(soma, key=lambda e: (soma[e], e == venus, e == marte))
    return ELEMENTOS[vencedor], porcentagens


def calcular_sexualidade(dados: DadosNascimento) -> MapaSexualidade:
    if not dados.hora_conhecida:
        raise ErroDados("O Mapa da Sexualidade precisa da hora de nascimento.")
    if not maior_de_idade(dados.data):
        raise ErroDados("O Mapa da Sexualidade é só para pessoas com 18 anos ou mais.")
    mapa = calcular_mapa(dados)
    sujeito = mapa.sujeito
    cuspides = {
        5: _cuspide(5, sujeito.fifth_house),
        7: _cuspide(7, sujeito.seventh_house),
        8: _cuspide(8, sujeito.eighth_house),
        12: _cuspide(12, sujeito.twelfth_house),
    }
    # A Lua Negra (Lilith média), que a Kerykeion calcula com a casa
    extra = _sujeito(
        dados, dados.hora, dados.minuto,
        ["Sun", "Ascendant", "Medium_Coeli", "Descendant", "Imum_Coeli", "Mean_Lilith"],
    )
    lilith = _posicao("mean_lilith", "Lua Negra (Lilith)", "lilith", "⚸", extra.mean_lilith, True)
    venus, marte, lua, plutao = (mapa.planeta(a) for a in ("venus", "mars", "moon", "pluto"))
    venus_marte = tom_venus_marte(venus, marte)
    plutao_toca = [p for p in (venus, marte, lua) if aspecto_maior(p.longitude, plutao.longitude, ORBE_PLUTAO) is not None]
    perfil, elementos = _perfil(mapa, cuspides, lilith)
    return MapaSexualidade(
        mapa=mapa,
        cuspides=cuspides,
        lilith=lilith,
        venus_marte=venus_marte,
        plutao_toca=plutao_toca,
        ingredientes=_ingredientes(mapa, lilith, venus_marte, plutao_toca),
        perfil=perfil,
        elementos=elementos,
    )


def chaves_sexualidade() -> list[str]:
    """Lista completa de textos que o PDF do Mapa da Sexualidade pode usar."""
    chaves = [
        "sexualidade/introducao/o-que-e-mapa-da-sexualidade",
        "sexualidade/introducao/como-ler",
        "sexualidade/introducao/ingredientes",
        "sexualidade/encerramento/despedida",
    ]
    chaves += [f"sexualidade/perfil/{e}" for e in ELEMENTOS.values()]
    chaves += [f"sexualidade/venus-marte/{t}" for t in NOMES_VENUS_MARTE]
    signos = [s[1] for s in SIGNOS.values()]
    for grupo in ("venus-signo", "marte-signo", "lua-signo", "casa5-signo", "casa7-signo",
                  "casa8-signo", "casa12-signo", "lilith-signo"):
        chaves += [f"sexualidade/{grupo}/{s}" for s in signos]
    chaves += [chave_casa("plutao-casa", c) for c in range(1, 13)]
    return chaves
