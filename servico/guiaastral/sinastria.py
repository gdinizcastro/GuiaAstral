"""Sinastria: compara os mapas de duas pessoas (foco no relacionamento amoroso).

O PDF da sinastria usa textos próprios, na pasta PASTA_TEXTOS/sinastria/:

    sinastria/introducao/o-que-e-sinastria.md, como-ler.md, afinidade.md, encontros.md
    sinastria/elementos/sol-fogo-ar.md         (Sol de um × Sol do outro, pelos elementos)
    sinastria/elementos/lua-terra-agua.md      (Lua × Lua; elementos na ordem fogo, terra, ar, agua)
    sinastria/lua/cancer.md                    (do que a pessoa precisa para se sentir amada)
    sinastria/venus/leao.md                    (como a pessoa ama)
    sinastria/marte/aries.md                   (o que desperta o desejo da pessoa)
    sinastria/aspecto/venus-marte-harmonia.md  (planeta de um × planeta do outro)
    sinastria/encerramento/despedida.md

Nos textos de lua/, venus/ e marte/, escreva {nome} onde deve entrar o primeiro nome da pessoa.

Nos aspectos, o tom é "conjuncao", "harmonia" (trígono e sextil) ou "tensao"
(quadratura e oposição), e os planetas seguem a ordem Sol, Lua, Mercúrio, Vênus,
Marte, Júpiter, Saturno (ex.: "sol-lua-tensao", "lua-lua-harmonia").
"""

from __future__ import annotations

from dataclasses import dataclass, field

from kerykeion import ChartDataFactory, ChartDrawer

from .calculo import DadosNascimento, Mapa, Posicao, calcular_mapa
from .traducoes import PLANETAS, formatar_grau

# Planetas que entram nos encontros entre os mapas, na ordem das chaves
PLANETAS_SINASTRIA = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn"]
# Pares lentos demais para dizer algo do casal (quase todo mundo da mesma idade tem)
PARES_IGNORADOS = {("jupiter", "jupiter"), ("saturn", "saturn"), ("jupiter", "saturn")}

# aspecto -> (nome, ângulo, orbe máxima, tom). Orbes mais justas que no mapa natal.
ASPECTOS_SINASTRIA = {
    "conjuncao": ("Conjunção", 0, 6.0, "conjuncao"),
    "oposicao": ("Oposição", 180, 6.0, "tensao"),
    "trigono": ("Trígono", 120, 5.0, "harmonia"),
    "quadratura": ("Quadratura", 90, 5.0, "tensao"),
    "sextil": ("Sextil", 60, 4.0, "harmonia"),
}
TONS = ("conjuncao", "harmonia", "tensao")

# Peso de cada par na ordem dos encontros (os mais marcantes para um casal vêm antes)
PESO_PAR = {
    ("sun", "moon"): 10, ("venus", "mars"): 10, ("moon", "moon"): 9, ("moon", "venus"): 9,
    ("sun", "venus"): 8, ("sun", "sun"): 8, ("venus", "venus"): 8, ("moon", "mars"): 7,
    ("sun", "mars"): 7, ("mars", "mars"): 6, ("mercury", "mercury"): 6, ("moon", "mercury"): 6,
    ("sun", "mercury"): 5, ("mercury", "venus"): 5, ("mercury", "mars"): 5,
    ("venus", "saturn"): 6, ("moon", "saturn"): 6, ("sun", "saturn"): 6, ("mars", "saturn"): 5,
    ("venus", "jupiter"): 5, ("moon", "jupiter"): 5, ("sun", "jupiter"): 5,
}

ELEMENTOS_CHAVE = {"Fogo": "fogo", "Terra": "terra", "Ar": "ar", "Água": "agua"}
ORDEM_ELEMENTOS = ["fogo", "terra", "ar", "agua"]
# Elementos que se completam (fogo e ar; terra e água) e os iguais combinam com facilidade
PARES_FACEIS = {("fogo", "fogo"), ("terra", "terra"), ("ar", "ar"), ("agua", "agua"),
                ("fogo", "ar"), ("terra", "agua")}

# Áreas do "termômetro" de afinidade: nome -> planetas que contam para ela
AREAS = {
    "Atração e romance": {"venus", "mars"},
    "Emoções e acolhimento": {"moon"},
    "Conversa e entendimento": {"mercury"},
    "Parceria e futuro": {"sun", "jupiter", "saturn"},
}


@dataclass
class Contato:
    """Um encontro entre um planeta de uma pessoa e um planeta da outra."""

    planeta_a: Posicao  # sempre da pessoa 1
    planeta_b: Posicao  # sempre da pessoa 2
    nome: str  # "Trígono"
    tipo: str  # "trigono"
    tom: str  # "conjuncao" | "harmonia" | "tensao"
    orbe: float

    @property
    def orbe_texto(self) -> str:
        return formatar_grau(self.orbe)


@dataclass
class Encontro:
    """Contatos que usam o mesmo texto (ex.: Vênus de A com Marte de B e vice-versa)."""

    chave: str  # "sinastria/aspecto/venus-marte-harmonia"
    tom: str
    peso: int
    contatos: list[Contato] = field(default_factory=list)


@dataclass
class Area:
    nome: str
    nota: int  # 0 a 100
    rotulo: str  # "Muito forte", "Forte", "Boa", "Em construção"


@dataclass
class Sinastria:
    mapa1: Mapa
    mapa2: Mapa
    encontros: list[Encontro]
    areas: list[Area]
    chave_sol: str  # "sinastria/elementos/sol-fogo-ar"
    chave_lua: str
    roda_svg: str
    avisos: list[str] = field(default_factory=list)

    @property
    def nome1(self) -> str:
        return primeiro_nome(self.mapa1.dados.nome)

    @property
    def nome2(self) -> str:
        return primeiro_nome(self.mapa2.dados.nome)

    def encontros_do_tom(self, tom: str) -> list[Encontro]:
        return [e for e in self.encontros if e.tom == tom]


def primeiro_nome(nome: str) -> str:
    partes = nome.split()
    return partes[0] if partes else nome


def _ordem(attr: str) -> int:
    return PLANETAS_SINASTRIA.index(attr)


def _par(a: str, b: str) -> tuple[str, str]:
    return (a, b) if _ordem(a) <= _ordem(b) else (b, a)


def chave_elementos(planeta: str, e1: str, e2: str) -> str:
    """Ex.: ("sol", "Água", "Fogo") -> "sinastria/elementos/sol-fogo-agua"."""
    k1, k2 = sorted((ELEMENTOS_CHAVE[e1], ELEMENTOS_CHAVE[e2]), key=ORDEM_ELEMENTOS.index)
    return f"sinastria/elementos/{planeta}-{k1}-{k2}"


def _contato(p1: Posicao, p2: Posicao) -> Contato | None:
    distancia = abs(p1.longitude - p2.longitude) % 360
    if distancia > 180:
        distancia = 360 - distancia
    for tipo, (nome, angulo, orbe_max, tom) in ASPECTOS_SINASTRIA.items():
        orbe = abs(distancia - angulo)
        if orbe <= orbe_max:
            return Contato(p1, p2, nome, tipo, tom, orbe)
    return None


def _contatos(mapa1: Mapa, mapa2: Mapa) -> list[Contato]:
    contatos = []
    for a in PLANETAS_SINASTRIA:
        for b in PLANETAS_SINASTRIA:
            if _par(a, b) in PARES_IGNORADOS:
                continue
            # Sem a hora, a Lua pode estar até ~7° longe da posição calculada: fora.
            if a == "moon" and not mapa1.dados.hora_conhecida:
                continue
            if b == "moon" and not mapa2.dados.hora_conhecida:
                continue
            c = _contato(mapa1.planeta(a), mapa2.planeta(b))
            if c:
                contatos.append(c)
    return contatos


def _agrupar(contatos: list[Contato]) -> list[Encontro]:
    grupos: dict[str, Encontro] = {}
    for c in contatos:
        a, b = _par(c.planeta_a.atributo, c.planeta_b.atributo)
        chave = f"sinastria/aspecto/{PLANETAS[a][1]}-{PLANETAS[b][1]}-{c.tom}"
        if chave not in grupos:
            grupos[chave] = Encontro(chave, c.tom, PESO_PAR.get((a, b), 3))
        grupos[chave].contatos.append(c)
    encontros = list(grupos.values())
    for e in encontros:
        e.contatos.sort(key=lambda c: c.orbe)
    encontros.sort(key=lambda e: (-e.peso, e.contatos[0].orbe))
    return encontros


def _rotulo(nota: int) -> str:
    if nota >= 80:
        return "Muito forte"
    if nota >= 65:
        return "Forte"
    if nota >= 50:
        return "Boa"
    return "Em construção"


def _areas(contatos: list[Contato], chave_sol: str, chave_lua: str) -> list[Area]:
    def elementos_faceis(chave: str) -> bool:
        _, e1, e2 = chave.rsplit("/", 1)[1].split("-")
        return (e1, e2) in PARES_FACEIS

    areas = []
    for nome, planetas in AREAS.items():
        nota = 50.0
        for c in contatos:
            envolvidos = {c.planeta_a.atributo, c.planeta_b.atributo}
            if not envolvidos & planetas:
                continue
            forca = 1.0 if c.orbe <= 2 else 0.7  # contatos mais exatos pesam mais
            if c.tom == "harmonia":
                nota += 12 * forca
            elif c.tom == "conjuncao":
                nota += (5 if "saturn" in envolvidos else 11) * forca
            elif nome == "Atração e romance":
                nota += 4 * forca  # na atração, um pouco de tensão vira faísca
            else:
                nota -= 6 * forca
        if nome == "Emoções e acolhimento":
            nota += 8 if elementos_faceis(chave_lua) else -2
        if nome == "Parceria e futuro":
            nota += 8 if elementos_faceis(chave_sol) else -2
        # Faixa de 35 a 96: astrologia descreve tendências, não sentença sobre o casal
        nota_final = int(round(min(96, max(35, nota))))
        areas.append(Area(nome, nota_final, _rotulo(nota_final)))
    return areas


def calcular_sinastria(dados1: DadosNascimento, dados2: DadosNascimento) -> Sinastria:
    mapa1 = calcular_mapa(dados1)
    mapa2 = calcular_mapa(dados2)

    contatos = _contatos(mapa1, mapa2)
    sol1, sol2 = mapa1.planeta("sun"), mapa2.planeta("sun")
    lua1, lua2 = mapa1.planeta("moon"), mapa2.planeta("moon")
    chave_sol = chave_elementos("sol", sol1.elemento, sol2.elemento)
    chave_lua = chave_elementos("lua", lua1.elemento, lua2.elemento)

    avisos = []
    sem_hora = [m.dados.nome for m in (mapa1, mapa2) if not m.dados.hora_conhecida]
    if sem_hora:
        quem = " e ".join(primeiro_nome(n) for n in sem_hora)
        avisos.append(
            f"Sem a hora de nascimento de {quem}, as posições foram calculadas para o meio-dia "
            "e os encontros que envolvem essa Lua ficaram de fora, porque ela anda rápido demais "
            "para dar certeza."
        )
    for m in (mapa1, mapa2):
        if m.lua_alternativa:
            avisos.append(
                f"No dia em que {primeiro_nome(m.dados.nome)} nasceu, a Lua mudou de signo. Sem a hora, "
                f"ela pode estar em {m.planeta('moon').signo} ou em {m.lua_alternativa[0]}: "
                "por isso aparecem os dois textos dessa Lua."
            )

    dados_grafico = ChartDataFactory.create_synastry_chart_data(
        mapa1.sujeito, mapa2.sujeito, include_house_comparison=False, include_relationship_score=False
    )
    desenho = ChartDrawer(
        chart_data=dados_grafico,
        chart_language="PT",
        theme="classic",
        transparent_background=True,
    )

    return Sinastria(
        mapa1=mapa1,
        mapa2=mapa2,
        encontros=_agrupar(contatos),
        areas=_areas(contatos, chave_sol, chave_lua),
        chave_sol=chave_sol,
        chave_lua=chave_lua,
        roda_svg=desenho.generate_wheel_only_svg_string(),
        avisos=avisos,
    )


def chaves_sinastria() -> list[str]:
    """Lista completa de textos que o PDF da sinastria pode usar."""
    from .traducoes import SIGNOS

    chaves = [
        "sinastria/introducao/o-que-e-sinastria",
        "sinastria/introducao/como-ler",
        "sinastria/introducao/afinidade",
        "sinastria/introducao/encontros",
        "sinastria/encerramento/despedida",
    ]
    for planeta in ("sol", "lua"):
        for i, e1 in enumerate(ORDEM_ELEMENTOS):
            for e2 in ORDEM_ELEMENTOS[i:]:
                chaves.append(f"sinastria/elementos/{planeta}-{e1}-{e2}")
    signos = [s[1] for s in SIGNOS.values()]
    for pasta in ("lua", "venus", "marte"):
        chaves += [f"sinastria/{pasta}/{s}" for s in signos]
    for i, a in enumerate(PLANETAS_SINASTRIA):
        for b in PLANETAS_SINASTRIA[i:]:
            if (a, b) in PARES_IGNORADOS:
                continue
            chaves += [f"sinastria/aspecto/{PLANETAS[a][1]}-{PLANETAS[b][1]}-{tom}" for tom in TONS]
    return chaves
