"""Previsões do Ano: os trânsitos dos planetas lentos sobre o mapa natal, de janeiro a dezembro.

Diferente da Revolução Solar (um mapa único, de aniversário a aniversário), aqui o ano é o
do calendário e o PDF mostra QUANDO cada fase acontece: Júpiter, Saturno, Urano, Netuno e
Plutão passando sobre os pontos pessoais do mapa de nascimento, com as datas de início,
fim e os dias de pico; a casa por onde Júpiter e Saturno passam (se a hora for conhecida);
os períodos de Mercúrio retrógrado; e um resumo de cada mês.

A hora de nascimento é opcional. Sem ela, ficam de fora o ascendente, o Meio do Céu, a Lua
natal (que anda demais num dia para dar datas confiáveis) e as casas.

Textos próprios, na pasta PASTA_TEXTOS/previsoes/:

    previsoes/introducao/o-que-sao-previsoes.md, como-ler.md
    previsoes/transito/jupiter-harmonia-sol.md   ({lento}-{tom}-{ponto})
        lento: jupiter, saturno, urano, netuno, plutao
        tom:   conjuncao, harmonia (trígono e sextil), tensao (quadratura e oposição)
        ponto: sol, lua, mercurio, venus, marte, ascendente, meio-do-ceu
    previsoes/casa-jupiter/casa-05.md            (Júpiter passando pela casa natal)
    previsoes/casa-saturno/casa-10.md
    previsoes/clima/oportunidades-1.md ... -3.md (o mesmo para ajustes, transformacao e
        tranquilo: três versões de cada, para os meses com o mesmo clima não repetirem o texto)
    previsoes/mercurio-retrogrado.md
    previsoes/encerramento/despedida.md
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, timedelta

from kerykeion.ephemeris_backend import EPHEMERIS_LOCK, ephe

from .calculo import DadosNascimento, ErroDados, Mapa, calcular_mapa
from .revolucao import AREAS_CASAS
from .traducoes import MESES, SIGNOS

# Planetas lentos: atributo -> (nome, chave, símbolo, código da efeméride, orbe em graus)
LENTOS = {
    "jupiter": ("Júpiter", "jupiter", "♃", ephe.JUPITER, 2.0),
    "saturn": ("Saturno", "saturno", "♄", ephe.SATURN, 2.0),
    "uranus": ("Urano", "urano", "♅", ephe.URANUS, 1.5),
    "neptune": ("Netuno", "netuno", "♆", ephe.NEPTUNE, 1.5),
    "pluto": ("Plutão", "plutao", "♇", ephe.PLUTO, 1.5),
}

# Pontos do mapa natal que recebem os trânsitos: atributo -> (nome com artigo, chave, área)
PONTOS = {
    "sun": ("o seu Sol", "sol", "identidade e vitalidade"),
    "moon": ("a sua Lua", "lua", "emoções, casa e família"),
    "mercury": ("o seu Mercúrio", "mercurio", "ideias, estudos e conversas"),
    "venus": ("a sua Vênus", "venus", "amor, prazer e dinheiro"),
    "mars": ("o seu Marte", "marte", "energia, coragem e iniciativa"),
    "ascendant": ("o seu Ascendente", "ascendente", "imagem, corpo e novos começos"),
    "medium_coeli": ("o seu Meio do Céu", "meio-do-ceu", "carreira, metas e reputação"),
}
PONTOS_PRECISAM_HORA = ("moon", "ascendant", "medium_coeli")

# Aspectos: ângulo -> (nome, tom). O orbe do sextil é menor (fator abaixo).
ASPECTOS_TRANSITO = {
    0: ("conjunção", "conjuncao"),
    60: ("sextil", "harmonia"),
    90: ("quadratura", "tensao"),
    120: ("trígono", "harmonia"),
    180: ("oposição", "tensao"),
}
FATOR_ORBE_SEXTIL = 0.75

TONS = {
    "conjuncao": "encontra",
    "harmonia": "em harmonia com",
    "tensao": "em tensão com",
}

# O que cada planeta lento traz, por tom (frase curta do calendário)
TEMAS = {
    "jupiter": {"conjuncao": "expansão e sorte", "harmonia": "portas que se abrem", "tensao": "excessos a dosar"},
    "saturn": {"conjuncao": "responsabilidade e maturidade", "harmonia": "construção sólida", "tensao": "cobranças e ajustes"},
    "uranus": {"conjuncao": "mudanças e liberdade", "harmonia": "novidades bem-vindas", "tensao": "imprevistos e rupturas"},
    "neptune": {"conjuncao": "sensibilidade e sonhos", "harmonia": "inspiração e intuição", "tensao": "confusão e idealização"},
    "pluto": {"conjuncao": "transformação profunda", "harmonia": "força interior", "tensao": "crises que renovam"},
}

PESO_LENTO = {"pluto": 5.0, "neptune": 4.5, "uranus": 4.5, "saturn": 4.0, "jupiter": 3.0}
PESO_PONTO = {
    "sun": 3.0, "moon": 2.5, "ascendant": 2.5, "medium_coeli": 2.5,
    "venus": 2.0, "mars": 2.0, "mercury": 1.5,
}
PESO_TOM = {"conjuncao": 1.2, "tensao": 1.1, "harmonia": 1.0}

CLIMAS = {
    "oportunidades": "Mês de oportunidades",
    "ajustes": "Mês de ajustes",
    "transformacao": "Mês de transformação",
    "tranquilo": "Mês de respiro",
}

MESES_CURTOS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


@dataclass
class Periodo:
    inicio: date
    fim: date
    picos: list[date]  # dias em que o aspecto fica exato
    comeca_antes: bool = False  # já vinha do ano anterior
    segue_depois: bool = False  # continua no ano seguinte

    @property
    def dias(self) -> int:
        return (self.fim - self.inicio).days + 1


@dataclass
class Transito:
    lento: str  # atributo (jupiter, saturn...)
    ponto: str  # atributo (sun, moon...)
    tom: str
    aspecto: str  # nome do aspecto mais frequente no ano (ex.: "trígono")
    periodos: list[Periodo]
    peso: float = 0.0

    @property
    def planeta_nome(self) -> str:
        return LENTOS[self.lento][0]

    @property
    def simbolo(self) -> str:
        return LENTOS[self.lento][2]

    @property
    def ponto_nome(self) -> str:
        return PONTOS[self.ponto][0]

    @property
    def chave(self) -> str:
        return f"previsoes/transito/{LENTOS[self.lento][1]}-{self.tom}-{PONTOS[self.ponto][1]}"

    @property
    def titulo(self) -> str:
        return f"{self.planeta_nome} {TONS[self.tom]} {self.ponto_nome}"

    @property
    def rotulo_curto(self) -> str:
        """Ex.: "Saturno · Ascendente" (linha do tempo)."""
        return f"{self.planeta_nome} · {self.ponto_nome.split()[-1] if self.ponto != 'medium_coeli' else 'Meio do Céu'}"

    @property
    def tema(self) -> str:
        return f"{TEMAS[self.lento][self.tom]} em {PONTOS[self.ponto][2]}"

    @property
    def dias(self) -> int:
        return sum(p.dias for p in self.periodos)

    @property
    def picos(self) -> list[date]:
        return [d for p in self.periodos for d in p.picos]

    @property
    def inicio(self) -> date:
        return self.periodos[0].inicio


@dataclass
class PassagemCasa:
    planeta: str  # "jupiter" ou "saturn"
    casa: int
    inicio: date
    fim: date

    @property
    def planeta_nome(self) -> str:
        return LENTOS[self.planeta][0]

    @property
    def simbolo(self) -> str:
        return LENTOS[self.planeta][2]

    @property
    def area(self) -> str:
        return AREAS_CASAS[self.casa]

    @property
    def chave(self) -> str:
        return f"previsoes/casa-{LENTOS[self.planeta][1]}/casa-{self.casa:02d}"


@dataclass
class Retrogrado:
    inicio: date
    fim: date
    signo: str


@dataclass
class ItemMes:
    transito: Transito
    quando: str  # ex.: "o mês todo", "até 14/03", "de 3 a 20/03"
    picos: list[date]


@dataclass
class Mes:
    numero: int
    nome: str
    itens: list[ItemMes]
    casas: list[PassagemCasa]
    retrogrados: list[Retrogrado]
    clima: str  # chave de CLIMAS

    @property
    def clima_nome(self) -> str:
        return CLIMAS[self.clima]


@dataclass
class Previsoes:
    dados: DadosNascimento
    ano: int
    mapa: Mapa
    transitos: list[Transito]  # em ordem de início no ano
    grandes: list[Transito]  # os mais marcantes, em ordem de peso
    casas: dict[str, list[PassagemCasa]]  # "jupiter"/"saturn" -> passagens no ano
    retrogrados: list[Retrogrado]
    meses: list[Mes]
    avisos: list[str] = field(default_factory=list)

    @property
    def primeiro_nome(self) -> str:
        partes = self.dados.nome.split()
        return partes[0] if partes else self.dados.nome

    @property
    def dias_no_ano(self) -> int:
        return 366 if calendar.isleap(self.ano) else 365

    def posicao_pct(self, dia: date) -> float:
        """Posição do dia na linha do tempo do ano, de 0 a 100."""
        dia = min(max(dia, date(self.ano, 1, 1)), date(self.ano, 12, 31))
        return round((dia - date(self.ano, 1, 1)).days * 100 / self.dias_no_ano, 2)

    def largura_pct(self, periodo: Periodo) -> float:
        return max(round(periodo.dias * 100 / self.dias_no_ano, 2), 0.8)


# ---------- utilidades ----------

def data_curta(d: date) -> str:
    return f"{d.day:02d}/{d.month:02d}"


def data_extenso(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]}"


def anos_disponiveis(hoje: date | None = None) -> tuple[int, int]:
    hoje = hoje or date.today()
    return hoje.year - 1, hoje.year + 1


def _longitude(jd: float, corpo: int) -> tuple[float, float]:
    with EPHEMERIS_LOCK:
        pos, _ = ephe.calc_ut(jd, corpo, ephe.FLG_SPEED)
    return pos[0] % 360, pos[3]


def _jd(d: date) -> float:
    return ephe.julday(d.year, d.month, d.day, 12.0)


def _desvio(longitude: float, ponto: float, angulo: int) -> float:
    """Distância (com sinal) até o aspecto exato. Troca de sinal = aspecto exato."""
    if angulo in (0, 180):
        return (longitude - ponto - angulo + 180) % 360 - 180
    separacao = abs((longitude - ponto + 180) % 360 - 180)  # 0 a 180
    return separacao - angulo


def _casa(longitude: float, cuspides: list[float]) -> int:
    for i in range(12):
        a, b = cuspides[i], cuspides[(i + 1) % 12]
        if (longitude - a) % 360 < (b - a) % 360:
            return i + 1
    return 12


def _cuspides(mapa: Mapa) -> list[float]:
    s = mapa.sujeito
    nomes = ["first", "second", "third", "fourth", "fifth", "sixth",
             "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
    return [float(getattr(s, f"{n}_house").abs_pos) for n in nomes]


def _pontos_natais(mapa: Mapa) -> dict[str, float]:
    pontos = {p.atributo: p.longitude for p in mapa.planetas if p.atributo in PONTOS}
    if mapa.ascendente:
        pontos["ascendant"] = mapa.ascendente.longitude
        pontos["medium_coeli"] = mapa.meio_do_ceu.longitude
    else:
        pontos.pop("moon", None)
    return pontos


# ---------- cálculo ----------

def _transitos(ano: int, pontos: dict[str, float], dias: list[date],
               longitudes: dict[str, list[float]]) -> list[Transito]:
    """dias inclui um dia antes de 1/1 e um depois de 31/12, para saber se o período continua."""
    primeiro, ultimo = date(ano, 1, 1), date(ano, 12, 31)
    resultado: dict[tuple[str, str, str], Transito] = {}
    for lento, (_, _, _, _, orbe_base) in LENTOS.items():
        lons = longitudes[lento]
        for ponto, lon_ponto in pontos.items():
            for angulo, (nome_aspecto, tom) in ASPECTOS_TRANSITO.items():
                orbe = orbe_base * (FATOR_ORBE_SEXTIL if angulo == 60 else 1)
                desvios = [_desvio(l, lon_ponto, angulo) for l in lons]
                periodos: list[Periodo] = []
                atual: list[int] = []
                for i, dv in enumerate(desvios + [999]):
                    if abs(dv) <= orbe:
                        atual.append(i)
                        continue
                    if not atual:
                        continue
                    ini, fim = atual[0], atual[-1]
                    picos = []
                    for j in range(max(ini, 1), fim + 1):
                        a, b = desvios[j - 1], desvios[j]
                        if a == 0 or (a < 0) != (b < 0):
                            dia = dias[j] if abs(b) <= abs(a) else dias[j - 1]
                            if primeiro <= dia <= ultimo and dia not in picos:
                                picos.append(dia)
                    inicio, final = max(dias[ini], primeiro), min(dias[fim], ultimo)
                    if inicio <= final:
                        periodos.append(Periodo(inicio, final, picos, dias[ini] < primeiro, dias[fim] > ultimo))
                    atual = []
                if not periodos:
                    continue
                chave = (lento, ponto, tom)
                if chave in resultado:
                    resultado[chave].periodos.extend(periodos)
                    resultado[chave].periodos.sort(key=lambda p: p.inicio)
                else:
                    resultado[chave] = Transito(lento, ponto, tom, nome_aspecto, periodos)
    for t in resultado.values():
        duracao = min(t.dias / 120, 1.0)
        t.peso = PESO_LENTO[t.lento] * PESO_PONTO[t.ponto] * PESO_TOM[t.tom] * (0.6 + 0.4 * duracao)
    return sorted(resultado.values(), key=lambda t: (t.inicio, -t.peso))


def _passagens(planeta: str, dias: list[date], longitudes: list[float],
               cuspides: list[float], ano: int) -> list[PassagemCasa]:
    passagens: list[PassagemCasa] = []
    for d, lon in zip(dias, longitudes):
        if d.year != ano:
            continue
        casa = _casa(lon, cuspides)
        if passagens and passagens[-1].casa == casa:
            passagens[-1].fim = d
        else:
            passagens.append(PassagemCasa(planeta, casa, d, d))
    return passagens


def _retrogrados(ano: int) -> list[Retrogrado]:
    resultado: list[Retrogrado] = []
    d = date(ano, 1, 1)
    while d.year == ano:
        lon, velocidade = _longitude(_jd(d), ephe.MERCURY)
        if velocidade < 0:
            if resultado and resultado[-1].fim == d - timedelta(days=1):
                resultado[-1].fim = d
            else:
                signo = SIGNOS[list(SIGNOS)[int(lon // 30)]][0]
                resultado.append(Retrogrado(d, d, signo))
        d += timedelta(days=1)
    return resultado


def _quando(periodo: Periodo, ano: int, mes: int) -> str | None:
    ini_mes = date(ano, mes, 1)
    fim_mes = date(ano, mes, calendar.monthrange(ano, mes)[1])
    if periodo.fim < ini_mes or periodo.inicio > fim_mes:
        return None
    comeca = periodo.inicio > ini_mes
    termina = periodo.fim < fim_mes
    if comeca and termina:
        return f"de {periodo.inicio.day} a {data_curta(periodo.fim)}"
    if comeca:
        return f"a partir de {data_curta(periodo.inicio)}"
    if termina:
        return f"até {data_curta(periodo.fim)}"
    return "o mês todo"


def _meses(ano: int, transitos: list[Transito], casas: dict[str, list[PassagemCasa]],
           retrogrados: list[Retrogrado]) -> list[Mes]:
    meses = []
    for m in range(1, 13):
        ini_mes = date(ano, m, 1)
        fim_mes = date(ano, m, calendar.monthrange(ano, m)[1])
        itens = []
        for t in transitos:
            for p in t.periodos:
                quando = _quando(p, ano, m)
                if quando:
                    itens.append(ItemMes(t, quando, [d for d in p.picos if d.month == m]))
        itens.sort(key=lambda i: -i.transito.peso)
        passagens = [
            c for lista in casas.values() for c in lista if c.inicio <= fim_mes and c.fim >= ini_mes
        ]
        retro = [r for r in retrogrados if r.inicio <= fim_mes and r.fim >= ini_mes]
        pontos = {"conjuncao": 0.0, "harmonia": 0.0, "tensao": 0.0}
        for i in itens:
            fator = 1.6 if i.picos else 1.0  # o mês do pico pesa mais
            pontos[i.transito.tom] += i.transito.peso * fator
        if not itens:
            clima = "tranquilo"
        elif pontos["conjuncao"] >= max(pontos["harmonia"], pontos["tensao"]):
            clima = "transformacao"
        elif pontos["harmonia"] >= pontos["tensao"]:
            clima = "oportunidades"
        else:
            clima = "ajustes"
        meses.append(Mes(m, MESES[m - 1].capitalize(), itens, passagens, retro, clima))
    return meses


def calcular_previsoes(dados: DadosNascimento, ano: int) -> Previsoes:
    minimo, maximo = anos_disponiveis()
    if not (minimo <= ano <= maximo):
        raise ErroDados(f"O ano das Previsões precisa estar entre {minimo} e {maximo}.")
    if ano <= dados.data.year:
        raise ErroDados("O ano das Previsões precisa ser depois do ano de nascimento.")

    mapa = calcular_mapa(dados)
    pontos = _pontos_natais(mapa)

    inicio = date(ano, 1, 1) - timedelta(days=1)
    total = (date(ano, 12, 31) - inicio).days + 2
    dias = [inicio + timedelta(days=i) for i in range(total)]
    jds = [_jd(d) for d in dias]
    longitudes = {
        lento: [_longitude(jd, info[3])[0] for jd in jds] for lento, info in LENTOS.items()
    }

    transitos = _transitos(ano, pontos, dias, longitudes)
    grandes = sorted(transitos, key=lambda t: -t.peso)[:4]

    casas: dict[str, list[PassagemCasa]] = {}
    avisos: list[str] = []
    if dados.hora_conhecida:
        cuspides = _cuspides(mapa)
        for planeta in ("jupiter", "saturn"):
            casas[planeta] = _passagens(planeta, dias, longitudes[planeta], cuspides, ano)
    else:
        avisos.append(
            "Como a hora de nascimento não foi informada, estas previsões não incluem o ascendente, "
            "o Meio do Céu, a Lua e as casas por onde Júpiter e Saturno passam. Os trânsitos sobre "
            "o Sol, Mercúrio, Vênus e Marte continuam valendo."
        )

    retrogrados = _retrogrados(ano)
    return Previsoes(
        dados=dados,
        ano=ano,
        mapa=mapa,
        transitos=transitos,
        grandes=grandes,
        casas=casas,
        retrogrados=retrogrados,
        meses=_meses(ano, transitos, casas, retrogrados),
        avisos=avisos,
    )


def chaves_previsoes() -> list[str]:
    """Lista completa de textos que o PDF das previsões pode usar."""
    chaves = [
        "previsoes/introducao/o-que-sao-previsoes",
        "previsoes/introducao/como-ler",
        "previsoes/mercurio-retrogrado",
        "previsoes/encerramento/despedida",
    ]
    chaves += [f"previsoes/clima/{c}-{n}" for c in CLIMAS for n in (1, 2, 3)]
    for _, chave_lento, *_ in LENTOS.values():
        for tom in TONS:
            chaves += [f"previsoes/transito/{chave_lento}-{tom}-{p[1]}" for p in PONTOS.values()]
    for planeta in ("jupiter", "saturno"):
        chaves += [f"previsoes/casa-{planeta}/casa-{c:02d}" for c in range(1, 13)]
    return chaves
