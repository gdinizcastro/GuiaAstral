"""Revolução Solar: o mapa do momento em que o Sol volta ao ponto exato do nascimento.

Ela é calculada para a cidade onde a pessoa vai estar no aniversário e vale de um
aniversário até o seguinte. Precisa da hora de nascimento: sem ela, o momento da
volta do Sol pode errar em até meio dia e o ascendente e as casas do ano não valem.

O PDF usa textos próprios, na pasta PASTA_TEXTOS/revolucao/:

    revolucao/introducao/o-que-e-revolucao-solar.md, como-ler.md, areas.md
    revolucao/ascendente/leao.md          (o tom do ano)
    revolucao/sol-casa/casa-10.md         (onde a energia do ano se concentra)
    revolucao/lua-signo/cancer.md         (o clima emocional do ano)
    revolucao/lua-casa/casa-04.md         (onde as emoções pedem atenção)
    revolucao/mercurio-casa/casa-03.md    (o mesmo para vênus, marte, jupiter e saturno)
    revolucao/encerramento/despedida.md
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from kerykeion import ChartDataFactory, ChartDrawer, PlanetaryReturnFactory

from .calculo import DadosNascimento, ErroDados, Posicao, _posicao, calcular_mapa
from .cidades import Cidade
from .traducoes import MESES, PLANETAS, SIGNOS

# Planetas cujas casas na revolução ganham texto, na ordem do PDF
PLANETAS_CASAS = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn"]

# Nome de cada casa como "área da vida" (linguagem para leigos)
AREAS_CASAS = {
    1: "Você, sua imagem e seus começos",
    2: "Dinheiro e valor próprio",
    3: "Conversas, estudos e trocas",
    4: "Casa e família",
    5: "Amor, prazer e criatividade",
    6: "Rotina, trabalho diário e saúde",
    7: "Parcerias e relacionamentos",
    8: "Transformações e recursos compartilhados",
    9: "Viagens, cursos e novos horizontes",
    10: "Carreira e reconhecimento",
    11: "Amizades, grupos e projetos",
    12: "Descanso, espiritualidade e bastidores",
}

# Peso de cada planeta para escolher as áreas em destaque do ano
PESO_AREA = {
    "sun": 4.0, "moon": 2.5, "jupiter": 2.5, "saturn": 2.0,
    "venus": 1.5, "mars": 1.5, "mercury": 1.0,
}


@dataclass
class AreaDestaque:
    casa: int
    nome: str
    planetas: list[Posicao]
    intensidade: int  # 0 a 100, em relação à área mais forte


@dataclass
class Revolucao:
    dados: DadosNascimento
    ano: int
    cidade: Cidade  # onde a pessoa vai estar no aniversário
    momento_local: datetime
    momento_utc: datetime
    proximo_aniversario: date
    planetas: list[Posicao]
    ascendente: Posicao
    meio_do_ceu: Posicao
    areas: list[AreaDestaque]
    roda_svg: str
    sol_natal: Posicao
    avisos: list[str] = field(default_factory=list)

    def planeta(self, atributo: str) -> Posicao:
        return next(p for p in self.planetas if p.atributo == atributo)

    @property
    def primeiro_nome(self) -> str:
        partes = self.dados.nome.split()
        return partes[0] if partes else self.dados.nome

    @property
    def momento_extenso(self) -> str:
        m = self.momento_local
        return f"{m.day} de {MESES[m.month - 1]} de {m.year}, às {m.hour}h{m.minute:02d}"

    @property
    def inicio_extenso(self) -> str:
        m = self.momento_local
        return f"{m.day:02d}/{m.month:02d}/{m.year}"

    @property
    def fim_extenso(self) -> str:
        p = self.proximo_aniversario
        return f"{p.day:02d}/{p.month:02d}/{p.year}"

    @property
    def planetas_com_texto(self) -> list[Posicao]:
        """Mercúrio a Saturno, que ganham um texto curto cada (Sol e Lua têm capítulo próprio)."""
        return [self.planeta(a) for a in PLANETAS_CASAS[2:]]


def chave_casa(chave_planeta: str, casa: int) -> str:
    return f"revolucao/{chave_planeta}-casa/casa-{casa:02d}"


def _aniversario(nascimento: date, ano: int) -> date:
    """Aniversário no ano pedido (quem nasceu em 29/02 faz aniversário em 28/02 nos outros anos)."""
    try:
        return nascimento.replace(year=ano)
    except ValueError:
        return date(ano, 2, 28)


def anos_disponiveis(hoje: date | None = None) -> tuple[int, int]:
    hoje = hoje or date.today()
    return hoje.year - 1, hoje.year + 2


def _areas(planetas: list[Posicao]) -> list[AreaDestaque]:
    pontos: dict[int, float] = {}
    por_casa: dict[int, list[Posicao]] = {}
    for p in planetas:
        if p.atributo not in PESO_AREA or not p.casa:
            continue
        pontos[p.casa] = pontos.get(p.casa, 0) + PESO_AREA[p.atributo]
        por_casa.setdefault(p.casa, []).append(p)
    tem_sol = {p.casa for p in planetas if p.atributo == "sun"}
    ordem = sorted(pontos, key=lambda c: (-pontos[c], c not in tem_sol, c))[:4]
    maximo = pontos[ordem[0]] if ordem else 1
    return [
        AreaDestaque(c, AREAS_CASAS[c], por_casa[c], int(round(pontos[c] * 100 / maximo)))
        for c in ordem
    ]


def calcular_revolucao(dados: DadosNascimento, ano: int, cidade: Cidade) -> Revolucao:
    if not dados.hora_conhecida:
        raise ErroDados("A Revolução Solar precisa da hora de nascimento.")
    minimo, maximo = anos_disponiveis()
    if not (minimo <= ano <= maximo):
        raise ErroDados(f"O ano da Revolução Solar precisa estar entre {minimo} e {maximo}.")
    aniversario = _aniversario(dados.data, ano)
    if aniversario <= dados.data:
        raise ErroDados("O ano da Revolução Solar precisa ser depois do ano de nascimento.")

    natal = calcular_mapa(dados)
    fabrica = PlanetaryReturnFactory(
        natal.sujeito,
        lng=cidade.lng,
        lat=cidade.lat,
        tz_str=cidade.fuso,
        city=cidade.nome or None,
        online=False,
    )
    # A volta do Sol cai no dia do aniversário ou a um dia dele: começa a busca 3 dias antes.
    inicio = aniversario - timedelta(days=3)
    volta = fabrica.next_return_from_date(inicio.year, inicio.month, inicio.day, return_type="Solar")
    seguinte = _aniversario(dados.data, ano + 1)

    planetas = [
        _posicao(attr, nome, chave, simb, getattr(volta, attr), True)
        for attr, (nome, chave, simb) in PLANETAS.items()
    ]
    ascendente = _posicao("ascendant", "Ascendente", "ascendente", "AC", volta.ascendant, True)
    meio_do_ceu = _posicao("medium_coeli", "Meio do Céu", "meio-do-ceu", "MC", volta.medium_coeli, True)

    avisos = []
    if natal.dados.cidade.geonames_id != cidade.geonames_id or natal.dados.cidade.nome != cidade.nome:
        avisos.append(
            f"Esta Revolução Solar foi calculada para {cidade.descricao}, onde você indicou que vai "
            "estar no aniversário. Se passar o aniversário em outra cidade, o ascendente e as casas "
            "do ano podem mudar."
        )

    dados_grafico = ChartDataFactory.create_single_wheel_return_chart_data(volta)
    desenho = ChartDrawer(
        chart_data=dados_grafico,
        chart_language="PT",
        theme="classic",
        transparent_background=True,
    )

    return Revolucao(
        dados=dados,
        ano=ano,
        cidade=cidade,
        momento_local=datetime.fromisoformat(volta.iso_formatted_local_datetime),
        momento_utc=datetime.fromisoformat(volta.iso_formatted_utc_datetime),
        proximo_aniversario=seguinte,
        planetas=planetas,
        ascendente=ascendente,
        meio_do_ceu=meio_do_ceu,
        areas=_areas(planetas),
        roda_svg=desenho.generate_wheel_only_svg_string(),
        sol_natal=natal.planeta("sun"),
        avisos=avisos,
    )


def chaves_revolucao() -> list[str]:
    """Lista completa de textos que o PDF da revolução solar pode usar."""
    chaves = [
        "revolucao/introducao/o-que-e-revolucao-solar",
        "revolucao/introducao/como-ler",
        "revolucao/introducao/areas",
        "revolucao/encerramento/despedida",
    ]
    signos = [s[1] for s in SIGNOS.values()]
    chaves += [f"revolucao/ascendente/{s}" for s in signos]
    chaves += [f"revolucao/lua-signo/{s}" for s in signos]
    for attr in PLANETAS_CASAS:
        chaves += [chave_casa(PLANETAS[attr][1], c) for c in range(1, 13)]
    return chaves
