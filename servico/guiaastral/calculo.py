"""Cálculo do mapa natal com a Kerykeion e organização dos dados em português."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from kerykeion import AstrologicalSubjectFactory, ChartDataFactory, ChartDrawer

from .cidades import Cidade
from .traducoes import (
    ASPECTOS,
    CASAS,
    MESES,
    NOME_KERYKEION_PARA_ATRIBUTO,
    PLANETAS,
    PLANETAS_PESSOAIS,
    SIGNOS,
    formatar_grau,
)

PONTOS_PLANETAS = [
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
]
PONTOS_ANGULOS = ["Ascendant", "Medium_Coeli", "Descendant", "Imum_Coeli"]


class ErroDados(ValueError):
    """Dados de nascimento inválidos (mensagem pensada para o cliente)."""


@dataclass(frozen=True)
class DadosNascimento:
    nome: str
    data: date
    hora: int | None  # None = hora desconhecida
    minuto: int | None
    cidade: Cidade

    def __post_init__(self):
        if not self.nome.strip():
            raise ErroDados("O nome não pode ficar vazio.")
        if not (date(1900, 1, 1) <= self.data <= date.today()):
            raise ErroDados("A data de nascimento precisa estar entre 1900 e hoje.")
        if (self.hora is None) != (self.minuto is None):
            raise ErroDados("Informe hora e minuto juntos, ou nenhum dos dois.")
        if self.hora is not None and not (0 <= self.hora <= 23 and 0 <= self.minuto <= 59):
            raise ErroDados("Hora de nascimento inválida.")

    @property
    def hora_conhecida(self) -> bool:
        return self.hora is not None

    @property
    def data_extenso(self) -> str:
        return f"{self.data.day} de {MESES[self.data.month - 1]} de {self.data.year}"

    @property
    def hora_extenso(self) -> str:
        if not self.hora_conhecida:
            return "hora desconhecida"
        return f"{self.hora}h{self.minuto:02d}"


@dataclass
class Posicao:
    atributo: str
    nome: str
    chave: str
    simbolo: str
    signo: str
    signo_chave: str
    signo_simbolo: str
    elemento: str
    modalidade: str
    grau: str
    casa: int | None
    retrogrado: bool
    longitude: float = 0.0  # posição absoluta no zodíaco (0-360), usada na sinastria


@dataclass
class Aspecto:
    planeta1: Posicao
    planeta2: Posicao
    nome: str
    chave: str  # ex.: "sol-trigono-lua"
    orbe: str


@dataclass
class Mapa:
    dados: DadosNascimento
    planetas: list[Posicao]
    ascendente: Posicao | None
    meio_do_ceu: Posicao | None
    aspectos: list[Aspecto]
    elementos: dict[str, int]  # porcentagens
    modalidades: dict[str, int]
    roda_svg: str
    avisos: list[str] = field(default_factory=list)
    # Sem hora, a Lua pode ter trocado de signo no dia: (nome, chave) do outro signo possível
    lua_alternativa: tuple[str, str] | None = None
    # Objeto da Kerykeion, usado para desenhar a roda dupla da sinastria
    sujeito: object = field(default=None, repr=False, compare=False)

    def planeta(self, atributo: str) -> Posicao:
        return next(p for p in self.planetas if p.atributo == atributo)


def _posicao(atributo: str, nome: str, chave: str, simbolo: str, ponto, com_casa: bool) -> Posicao:
    signo, signo_chave, elemento, modalidade, signo_simbolo = SIGNOS[ponto.sign]
    return Posicao(
        atributo=atributo,
        nome=nome,
        chave=chave,
        simbolo=simbolo,
        signo=signo,
        signo_chave=signo_chave,
        signo_simbolo=signo_simbolo,
        elemento=elemento,
        modalidade=modalidade,
        grau=formatar_grau(ponto.position),
        casa=CASAS.get(ponto.house) if com_casa and ponto.house else None,
        retrogrado=bool(ponto.retrograde),
        longitude=float(ponto.abs_pos),
    )


def _sujeito(dados: DadosNascimento, hora: int, minuto: int, pontos: list[str]):
    c = dados.cidade
    return AstrologicalSubjectFactory.from_birth_data(
        name=dados.nome,
        year=dados.data.year,
        month=dados.data.month,
        day=dados.data.day,
        hour=hora,
        minute=minuto,
        lng=c.lng,
        lat=c.lat,
        tz_str=c.fuso,
        city=c.nome or None,
        online=False,
        suppress_geonames_warning=True,
        houses_system_identifier="P",  # Placidus, o mais usado no Brasil
        active_points=pontos,
    )


def _porcentagens(contagem: dict[str, int]) -> dict[str, int]:
    total = sum(contagem.values()) or 1
    return {k: round(v * 100 / total) for k, v in contagem.items()}


def calcular_mapa(dados: DadosNascimento) -> Mapa:
    conhecida = dados.hora_conhecida
    hora, minuto = (dados.hora, dados.minuto) if conhecida else (12, 0)
    pontos = PONTOS_PLANETAS + (PONTOS_ANGULOS if conhecida else [])

    sujeito = _sujeito(dados, hora, minuto, pontos)
    dados_grafico = ChartDataFactory.create_natal_chart_data(sujeito)

    planetas = [
        _posicao(attr, nome, chave, simb, getattr(sujeito, attr), conhecida)
        for attr, (nome, chave, simb) in PLANETAS.items()
    ]
    por_atributo = {p.atributo: p for p in planetas}

    ascendente = meio_do_ceu = None
    if conhecida:
        ascendente = _posicao("ascendant", "Ascendente", "ascendente", "AC", sujeito.ascendant, True)
        meio_do_ceu = _posicao("medium_coeli", "Meio do Céu", "meio-do-ceu", "MC", sujeito.medium_coeli, True)

    avisos: list[str] = []
    lua_alternativa = None
    if not conhecida:
        avisos.append(
            "Como a hora de nascimento não foi informada, este mapa não traz ascendente "
            "nem casas astrológicas, e as posições foram calculadas para o meio-dia."
        )
        inicio = _sujeito(dados, 0, 0, ["Moon"]).moon.sign
        fim = _sujeito(dados, 23, 59, ["Moon"]).moon.sign
        if inicio != fim:
            outro = inicio if sujeito.moon.sign == fim else fim
            lua_alternativa = (SIGNOS[outro][0], SIGNOS[outro][1])
            avisos.append(
                f"Atenção: no dia do seu nascimento a Lua mudou de {SIGNOS[inicio][0]} "
                f"para {SIGNOS[fim][0]}. Sem a hora exata, não dá para saber qual dos dois "
                "é o signo da sua Lua. Leia os dois textos e veja qual combina mais com você."
            )

    ordem = list(PLANETAS)
    aspectos: list[Aspecto] = []
    for a in dados_grafico.aspects:
        attr1 = NOME_KERYKEION_PARA_ATRIBUTO.get(a.p1_name)
        attr2 = NOME_KERYKEION_PARA_ATRIBUTO.get(a.p2_name)
        if not attr1 or not attr2 or a.aspect not in ASPECTOS:
            continue
        if attr1 not in PLANETAS_PESSOAIS and attr2 not in PLANETAS_PESSOAIS:
            continue
        if not conhecida and "moon" in (attr1, attr2):
            continue  # a Lua anda ~13° por dia: sem hora, os aspectos dela não são confiáveis
        nome, chave_aspecto, orbe_max = ASPECTOS[a.aspect]
        if abs(a.orbit) > orbe_max:
            continue
        if ordem.index(attr1) > ordem.index(attr2):
            attr1, attr2 = attr2, attr1
        p1, p2 = por_atributo[attr1], por_atributo[attr2]
        aspectos.append(
            Aspecto(p1, p2, nome, f"{p1.chave}-{chave_aspecto}-{p2.chave}", formatar_grau(abs(a.orbit)))
        )
    aspectos.sort(key=lambda x: (ordem.index(x.planeta1.atributo), ordem.index(x.planeta2.atributo)))

    elementos = {"Fogo": 0, "Terra": 0, "Ar": 0, "Água": 0}
    modalidades = {"Cardinal": 0, "Fixo": 0, "Mutável": 0}
    for p in planetas + ([ascendente] if ascendente else []):
        elementos[p.elemento] += 1
        modalidades[p.modalidade] += 1

    desenho = ChartDrawer(
        chart_data=dados_grafico,
        chart_language="PT",
        theme="classic",
        transparent_background=True,
    )

    return Mapa(
        dados=dados,
        planetas=planetas,
        ascendente=ascendente,
        meio_do_ceu=meio_do_ceu,
        aspectos=aspectos,
        elementos=_porcentagens(elementos),
        modalidades=_porcentagens(modalidades),
        roda_svg=desenho.generate_wheel_only_svg_string(),
        avisos=avisos,
        lua_alternativa=lua_alternativa,
        sujeito=sujeito,
    )
