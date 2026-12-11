"""Conteúdo diário do site: horóscopo dos 12 signos e "energias do dia".

Tudo é calculado aqui, a partir do céu do dia (Kerykeion), sem depender de outros sites:

- Fase da Lua: ângulo entre Sol e Lua. O nome segue o calendário popular brasileiro
  (a fase começa no instante exato da Nova, Quarto Crescente, Cheia e Quarto Minguante).
- Horóscopo de cada signo (signo solar): cada signo é tratado como a "casa 1" e os demais
  seguem na ordem (casas solares). O panorama do dia vem da casa onde a Lua está; amor, da
  casa de Vênus; trabalho, da casa de Marte; o conselho, da fase da Lua.
- Reflexão do dia: uma por dia do ano.
- Cor da semana e do mês: numerologia da data (segunda-feira da semana / mês e ano), cruzada
  com o elemento do signo em que o Sol está.
- Número da sorte: numerologia da data (dia universal); o de cada signo cruza esse número
  com a posição do signo no zodíaco.

Os textos (bancos de frases) ficam FORA do repositório, em PASTA_TEXTOS/diario/.
Cada arquivo .md traz várias versões de uma frase, uma por parágrafo (linha em branco
entre elas). A versão do dia é escolhida em rodízio, então o texto muda todo dia e não se
repete em dias seguidos. Veja textos_exemplo/diario/ para o formato.
"""

from __future__ import annotations

import hashlib
import math
import re
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from kerykeion import AstrologicalSubjectFactory

from .textos import primeiro_paragrafo
from .traducoes import MESES, SIGNOS

FUSO = "America/Sao_Paulo"
# Brasília: o céu do dia é calculado para o horário de Brasília
LAT, LNG = -15.78, -47.93

ORDEM_SIGNOS = list(SIGNOS)  # Ari, Tau, ... Pis

# Datas aproximadas de cada signo solar (variam 1 dia de ano para ano)
DATAS_SIGNOS = {
    "aries": "21/3 a 19/4",
    "touro": "20/4 a 20/5",
    "gemeos": "21/5 a 20/6",
    "cancer": "21/6 a 22/7",
    "leao": "23/7 a 22/8",
    "virgem": "23/8 a 22/9",
    "libra": "23/9 a 22/10",
    "escorpiao": "23/10 a 21/11",
    "sagitario": "22/11 a 21/12",
    "capricornio": "22/12 a 19/1",
    "aquario": "20/1 a 18/2",
    "peixes": "19/2 a 20/3",
}

# Assunto de cada casa solar, em linguagem simples (usado nas frases de ligação)
TEMAS_CASAS = {
    1: "você, sua imagem e seus começos",
    2: "dinheiro, segurança e o que você valoriza",
    3: "conversas, estudos e pequenos deslocamentos",
    4: "casa, família e suas raízes",
    5: "prazer, criatividade e romance",
    6: "rotina, trabalho do dia a dia e saúde",
    7: "parcerias, relacionamentos e acordos",
    8: "intimidade, finanças compartilhadas e transformações",
    9: "viagens, estudos e novos horizontes",
    10: "carreira, metas e reconhecimento",
    11: "amizades, grupos e planos para o futuro",
    12: "descanso, intuição e vida interior",
}

# Fases (calendário popular): índice = ângulo Sol-Lua // 90
FASES = (
    ("Lua Nova", "nova"),
    ("Lua Crescente", "crescente"),
    ("Lua Cheia", "cheia"),
    ("Lua Minguante", "minguante"),
)
# Nome do instante exato de cada fase
FASES_EXATAS = ("Lua Nova", "Quarto Crescente", "Lua Cheia", "Quarto Minguante")

# Cores: número (1 a 9) -> elemento -> (nome, hex)
CORES = {
    1: {"Fogo": ("Vermelho-rubi", "#B3262E"), "Terra": ("Terracota", "#B5543A"),
        "Ar": ("Coral", "#E8735A"), "Água": ("Vinho", "#7A1F35")},
    2: {"Fogo": ("Laranja-vivo", "#E8742A"), "Terra": ("Caramelo", "#B8722F"),
        "Ar": ("Pêssego", "#F2A97A"), "Água": ("Cobre", "#A0522D")},
    3: {"Fogo": ("Amarelo-ouro", "#E3A92B"), "Terra": ("Mostarda", "#C49A2C"),
        "Ar": ("Amarelo-claro", "#F2D46B"), "Água": ("Âmbar", "#C98A1A")},
    4: {"Fogo": ("Verde-limão", "#8DBA3C"), "Terra": ("Verde-oliva", "#6B7A3A"),
        "Ar": ("Verde-menta", "#8FD1B5"), "Água": ("Verde-esmeralda", "#1E7A5A")},
    5: {"Fogo": ("Azul-turquesa", "#1FA3A8"), "Terra": ("Azul-petróleo", "#22566B"),
        "Ar": ("Azul-celeste", "#7DB8E3"), "Água": ("Azul-marinho", "#1F3A6B")},
    6: {"Fogo": ("Rosa-pink", "#D9467E"), "Terra": ("Rosa-antigo", "#C48A8F"),
        "Ar": ("Rosa-claro", "#F2B8C6"), "Água": ("Malva", "#9C5C7A")},
    7: {"Fogo": ("Magenta", "#A8327A"), "Terra": ("Ameixa", "#5E3550"),
        "Ar": ("Lilás", "#B9A2D8"), "Água": ("Índigo", "#3B3478")},
    8: {"Fogo": ("Bronze", "#A8702E"), "Terra": ("Marrom-café", "#6B4A32"),
        "Ar": ("Bege", "#D9C3A0"), "Água": ("Cinza-chumbo", "#4A5059")},
    9: {"Fogo": ("Dourado", "#DFB365"), "Terra": ("Champanhe", "#D8C29A"),
        "Ar": ("Branco-pérola", "#F4EFE6"), "Água": ("Prata", "#B8BEC6")},
}

DIAS_SEMANA = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")


# ---------------------------------------------------------------- bancos de frases


class Banco:
    """Bancos de frases em PASTA_TEXTOS/diario/. Uma versão por parágrafo."""

    def __init__(self, pasta: Path):
        self.pasta = Path(pasta) / "diario"
        self._cache: dict[str, list[str]] = {}
        self.faltantes: list[str] = []

    def versoes(self, chave: str) -> list[str]:
        if chave not in self._cache:
            arquivo = self.pasta / f"{chave}.md"
            versoes: list[str] = []
            if arquivo.is_file():
                for bloco in re.split(r"\n\s*\n", arquivo.read_text(encoding="utf-8")):
                    texto = primeiro_paragrafo(bloco)
                    if texto:
                        versoes.append(texto)
            else:
                self.faltantes.append(chave)
            self._cache[chave] = versoes
        return self._cache[chave]

    def escolher(self, chave: str, dia: date, deslocamento: int = 0) -> str | None:
        """Versão do dia, em rodízio: dias seguidos nunca repetem (se houver 2+ versões)."""
        versoes = self.versoes(chave)
        if not versoes:
            return None
        return versoes[(dia.toordinal() + deslocamento) % len(versoes)]


def _semente(*partes: object) -> int:
    """Número estável (igual em qualquer servidor) a partir de um texto."""
    return int(hashlib.sha256("|".join(map(str, partes)).encode()).hexdigest()[:8], 16)


# ---------------------------------------------------------------- numerologia


def reduzir(n: int, mestres: bool = False) -> int:
    """Soma os algarismos até sobrar um (1 a 9). Com mestres=True, 11 e 22 ficam como estão."""
    while n > 9 and not (mestres and n in (11, 22)):
        n = sum(int(c) for c in str(n))
    return n


def numero_da_data(d: date, mestres: bool = False) -> int:
    return reduzir(sum(int(c) for c in d.strftime("%d%m%Y")), mestres)


# ---------------------------------------------------------------- céu do dia


def _ceu(momento: datetime, pontos: list[str]):
    return AstrologicalSubjectFactory.from_birth_data(
        name="Ceu do dia",
        year=momento.year,
        month=momento.month,
        day=momento.day,
        hour=momento.hour,
        minute=momento.minute,
        lng=LNG,
        lat=LAT,
        tz_str=FUSO,
        online=False,
        suppress_geonames_warning=True,
        active_points=pontos,
    )


def _angulo_lua(momento: datetime) -> float:
    s = _ceu(momento, ["Sun", "Moon"])
    return (s.moon.abs_pos - s.sun.abs_pos) % 360


def _signo_lua(momento: datetime) -> str:
    return _ceu(momento, ["Moon"]).moon.sign


def _bissecao(inicio: datetime, fim: datetime, mudou) -> datetime:
    """Primeiro minuto entre inicio e fim em que mudou(momento) é verdadeiro."""
    while (fim - inicio) > timedelta(minutes=1):
        meio = inicio + (fim - inicio) / 2
        meio = meio.replace(second=0, microsecond=0)
        if meio <= inicio:
            break
        if mudou(meio):
            fim = meio
        else:
            inicio = meio
    return fim


def _hora(momento: datetime) -> str:
    return f"{momento.hour}h{momento.minute:02d}"


@dataclass
class Ceu:
    dia: date
    posicoes: dict[str, object]  # atributo -> ponto da Kerykeion (ao meio-dia)
    lua_signo: str  # signo principal da Lua no dia (abreviação Kerykeion)
    lua_ingresso: tuple[str, str, str] | None  # (signo antes, signo depois, hora)
    fase: int  # 0..3 (índice em FASES), pela situação no fim do dia
    fase_exata: tuple[int, str, str] | None  # (índice, hora, signo da Lua) se uma fase principal começa hoje
    iluminacao: int  # % iluminada ao meio-dia
    crescendo: bool


def calcular_ceu(dia: date) -> Ceu:
    inicio = datetime(dia.year, dia.month, dia.day, 0, 0)
    meio_dia = inicio.replace(hour=12)
    fim = inicio.replace(hour=23, minute=59)

    principal = _ceu(meio_dia, ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"])
    posicoes = {a: getattr(principal, a) for a in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn")}

    # Lua mudando de signo durante o dia
    signo_inicio, signo_fim = _signo_lua(inicio), _signo_lua(fim)
    lua_ingresso = None
    lua_signo = principal.moon.sign
    if signo_inicio != signo_fim:
        momento = _bissecao(inicio, fim, lambda m: _signo_lua(m) != signo_inicio)
        lua_ingresso = (signo_inicio, signo_fim, _hora(momento))
        # O signo principal é o que ocupa a maior parte do dia
        lua_signo = signo_fim if momento.hour < 12 else signo_inicio

    angulo_inicio, angulo_meio, angulo_fim = _angulo_lua(inicio), _angulo_lua(meio_dia), _angulo_lua(fim)
    fase = int(angulo_fim // 90) % 4
    fase_exata = None
    if int(angulo_inicio // 90) % 4 != fase:
        momento = _bissecao(inicio, fim, lambda m: int(_angulo_lua(m) // 90) % 4 == fase)
        fase_exata = (fase, _hora(momento), _signo_lua(momento))

    iluminacao = round((1 - math.cos(math.radians(angulo_meio))) / 2 * 100)
    return Ceu(
        dia=dia,
        posicoes=posicoes,
        lua_signo=lua_signo,
        lua_ingresso=lua_ingresso,
        fase=fase,
        fase_exata=fase_exata,
        iluminacao=iluminacao,
        crescendo=angulo_meio < 180,
    )


def _casa(signo_planeta: str, signo_base: str) -> int:
    return (ORDEM_SIGNOS.index(signo_planeta) - ORDEM_SIGNOS.index(signo_base)) % 12 + 1


# ---------------------------------------------------------------- montagem


def data_extenso(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _cor(numero: int, elemento: str, banco: Banco, dia: date, deslocamento: int) -> dict:
    nome, hexa = CORES[numero][elemento]
    partes = [
        banco.escolher(f"energias/cor/numero-{numero}", dia, deslocamento),
        banco.escolher(f"energias/cor/elemento-{elemento.lower().replace('á', 'a')}", dia, deslocamento),
    ]
    return {"nome": nome, "hex": hexa, "numero": numero, "elemento": elemento, "texto": " ".join(p for p in partes if p) or None}


def _signo_do_sol(dia: date) -> str:
    return _ceu(datetime(dia.year, dia.month, dia.day, 12, 0), ["Sun"]).sun.sign


def montar_diario(dia: date, pasta_textos: Path) -> dict:
    banco = Banco(pasta_textos)
    ceu = calcular_ceu(dia)
    sol, venus, marte, mercurio = (ceu.posicoes[a] for a in ("sun", "venus", "mars", "mercury"))
    fase_nome, fase_chave = FASES[ceu.fase]

    lua_nome, lua_chave, lua_elemento, _, lua_simbolo = SIGNOS[ceu.lua_signo]
    lua = {
        "signo": lua_nome,
        "signo_chave": lua_chave,
        "signo_simbolo": lua_simbolo,
        "elemento": lua_elemento,
        "fase": fase_nome,
        "fase_chave": fase_chave,
        "iluminacao": ceu.iluminacao,
        "crescendo": ceu.crescendo,
        "fase_exata": (
            {"nome": FASES_EXATAS[ceu.fase_exata[0]], "hora": ceu.fase_exata[1], "signo": SIGNOS[ceu.fase_exata[2]][0]}
            if ceu.fase_exata
            else None
        ),
        "ingresso": (
            {"de": SIGNOS[ceu.lua_ingresso[0]][0], "para": SIGNOS[ceu.lua_ingresso[1]][0], "hora": ceu.lua_ingresso[2]}
            if ceu.lua_ingresso
            else None
        ),
        "dica": banco.escolher(f"energias/fase/{fase_chave}", dia),
    }

    # Número da sorte do dia (dia universal, com 11 e 22)
    universal = numero_da_data(dia, mestres=True)
    numero = {"numero": universal, "texto": banco.escolher(f"energias/numero/{universal}", dia)}

    # Cor da semana: segunda-feira da semana; cor do mês: mês e ano, Sol no dia 15
    segunda = dia - timedelta(days=dia.weekday())
    elemento_semana = SIGNOS[_signo_do_sol(segunda)][2]
    cor_semana = _cor(numero_da_data(segunda), elemento_semana, banco, segunda, 0)
    num_mes = reduzir(sum(int(c) for c in f"{dia.month}{dia.year}"))
    elemento_mes = SIGNOS[_signo_do_sol(dia.replace(day=15))][2]
    cor_mes = _cor(num_mes, elemento_mes, banco, dia.replace(day=1), 1)

    reflexoes = banco.versoes("energias/reflexoes")
    reflexao = reflexoes[(dia.timetuple().tm_yday - 1) % len(reflexoes)] if reflexoes else None

    ceu_resumo = [
        {
            "planeta": nome,
            "signo": SIGNOS[ceu.posicoes[attr].sign][0],
            "retrogrado": bool(ceu.posicoes[attr].retrograde),
        }
        for attr, nome in (("sun", "Sol"), ("moon", "Lua"), ("mercury", "Mercúrio"), ("venus", "Vênus"), ("mars", "Marte"))
    ]

    signos = []
    for i, abrev in enumerate(ORDEM_SIGNOS):
        nome, chave, elemento, modalidade, simbolo = SIGNOS[abrev]
        desl = _semente(chave) % 97
        casa_lua = _casa(ceu.lua_signo, abrev)
        casa_venus = _casa(venus.sign, abrev)
        casa_marte = _casa(marte.sign, abrev)

        geral = banco.escolher(f"horoscopo/geral/casa-{casa_lua:02d}", dia, desl)
        if geral and ceu.lua_ingresso:
            de, para, hora = ceu.lua_ingresso
            outro = para if ceu.lua_signo == de else de
            casa_outro = _casa(outro, abrev)
            if ceu.lua_signo == de:
                geral += f" A partir das {hora}, a Lua entra em {SIGNOS[outro][0]} e o foco passa para {TEMAS_CASAS[casa_outro]}."
            else:
                geral += f" Até as {hora}, a Lua ainda passa por {SIGNOS[outro][0]}, mexendo com {TEMAS_CASAS[casa_outro]}."

        destaques = []
        if sol.sign == abrev:
            destaques.append(banco.escolher("horoscopo/destaque/temporada", dia, desl))
        if mercurio.retrograde:
            destaques.append(banco.escolher("horoscopo/destaque/mercurio-retrogrado", dia, desl))
        if ceu.fase_exata and ceu.fase_exata[0] in (0, 2):
            tipo = "lua-nova" if ceu.fase_exata[0] == 0 else "lua-cheia"
            frase = banco.escolher(f"horoscopo/destaque/{tipo}", dia, desl)
            if frase:
                _, hora_fase, signo_fase = ceu.fase_exata
                destaques.append(
                    f"{FASES_EXATAS[ceu.fase_exata[0]]} hoje, às {hora_fase}, em {SIGNOS[signo_fase][0]}, "
                    f"no seu setor de {TEMAS_CASAS[_casa(signo_fase, abrev)]}. {frase}"
                )

        n1 = reduzir(universal + i + 1)
        n2 = reduzir(dia.day + 2 * (i + 1))
        signos.append(
            {
                "nome": nome,
                "chave": chave,
                "simbolo": simbolo,
                "datas": DATAS_SIGNOS[chave],
                "elemento": elemento,
                "modalidade": modalidade,
                "casa_lua": casa_lua,
                "tema_dia": TEMAS_CASAS[casa_lua],
                "geral": geral,
                "amor": banco.escolher(f"horoscopo/amor/casa-{casa_venus:02d}", dia, desl),
                "trabalho": banco.escolher(f"horoscopo/trabalho/casa-{casa_marte:02d}", dia, desl),
                "conselho": banco.escolher(f"horoscopo/conselho/{fase_chave}", dia, desl),
                "destaques": [d for d in destaques if d],
                "numero_sorte": n1 * 10 + n2,
                "cor": CORES[n1][elemento][0],
                "cor_hex": CORES[n1][elemento][1],
            }
        )

    return {
        "data": dia.isoformat(),
        "data_extenso": data_extenso(dia),
        "dia_semana": DIAS_SEMANA[dia.weekday()],
        "lua": lua,
        "ceu": ceu_resumo,
        "reflexao": reflexao,
        "numero": numero,
        "cor_semana": cor_semana,
        "cor_mes": {**cor_mes, "mes": MESES[dia.month - 1]},
        "signos": signos,
        "textos_faltando": sorted(set(banco.faltantes)),
    }


def hoje() -> date:
    return datetime.now(ZoneInfo(FUSO)).date()


class CacheDiario:
    """Guarda o resultado de cada dia na memória por algumas horas (o cálculo leva ~1 s)."""

    def __init__(self, pasta_textos: Path, validade_segundos: int = 3600):
        self.pasta_textos = pasta_textos
        self.validade = validade_segundos
        self._dados: dict[date, tuple[float, dict]] = {}
        self._trava = threading.Lock()

    def obter(self, dia: date) -> dict:
        with self._trava:
            item = self._dados.get(dia)
            if item and time.time() - item[0] < self.validade:
                return item[1]
        resultado = montar_diario(dia, self.pasta_textos)
        with self._trava:
            if len(self._dados) > 20:
                self._dados.clear()
            self._dados[dia] = (time.time(), resultado)
        return resultado
