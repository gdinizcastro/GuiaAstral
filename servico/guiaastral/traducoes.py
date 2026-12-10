"""Nomes em português e "chaves" usadas para achar os textos de interpretação."""

# Signos: abreviação usada pela Kerykeion -> (nome, chave, elemento, modalidade, símbolo)
SIGNOS = {
    "Ari": ("Áries", "aries", "Fogo", "Cardinal", "♈\ufe0e"),
    "Tau": ("Touro", "touro", "Terra", "Fixo", "♉\ufe0e"),
    "Gem": ("Gêmeos", "gemeos", "Ar", "Mutável", "♊\ufe0e"),
    "Can": ("Câncer", "cancer", "Água", "Cardinal", "♋\ufe0e"),
    "Leo": ("Leão", "leao", "Fogo", "Fixo", "♌\ufe0e"),
    "Vir": ("Virgem", "virgem", "Terra", "Mutável", "♍\ufe0e"),
    "Lib": ("Libra", "libra", "Ar", "Cardinal", "♎\ufe0e"),
    "Sco": ("Escorpião", "escorpiao", "Água", "Fixo", "♏\ufe0e"),
    "Sag": ("Sagitário", "sagitario", "Fogo", "Mutável", "♐\ufe0e"),
    "Cap": ("Capricórnio", "capricornio", "Terra", "Cardinal", "♑\ufe0e"),
    "Aqu": ("Aquário", "aquario", "Ar", "Fixo", "♒\ufe0e"),
    "Pis": ("Peixes", "peixes", "Água", "Mutável", "♓\ufe0e"),
}

# Planetas usados no PDF, na ordem em que aparecem.
# atributo da Kerykeion -> (nome, chave, símbolo)
PLANETAS = {
    "sun": ("Sol", "sol", "☉"),
    "moon": ("Lua", "lua", "☽"),
    "mercury": ("Mercúrio", "mercurio", "☿"),
    "venus": ("Vênus", "venus", "♀"),
    "mars": ("Marte", "marte", "♂"),
    "jupiter": ("Júpiter", "jupiter", "♃"),
    "saturn": ("Saturno", "saturno", "♄"),
    "uranus": ("Urano", "urano", "♅"),
    "neptune": ("Netuno", "netuno", "♆"),
    "pluto": ("Plutão", "plutao", "♇"),
}

# Nome do planeta na Kerykeion ("Sun") -> atributo ("sun")
NOME_KERYKEION_PARA_ATRIBUTO = {
    "Sun": "sun",
    "Moon": "moon",
    "Mercury": "mercury",
    "Venus": "venus",
    "Mars": "mars",
    "Jupiter": "jupiter",
    "Saturn": "saturn",
    "Uranus": "uranus",
    "Neptune": "neptune",
    "Pluto": "pluto",
}

PLANETAS_PESSOAIS = ("sun", "moon", "mercury", "venus", "mars")

CASAS = {
    "First_House": 1,
    "Second_House": 2,
    "Third_House": 3,
    "Fourth_House": 4,
    "Fifth_House": 5,
    "Sixth_House": 6,
    "Seventh_House": 7,
    "Eighth_House": 8,
    "Ninth_House": 9,
    "Tenth_House": 10,
    "Eleventh_House": 11,
    "Twelfth_House": 12,
}

# Aspectos principais: nome na Kerykeion -> (nome, chave, orbe máxima em graus)
ASPECTOS = {
    "conjunction": ("Conjunção", "conjuncao", 8.0),
    "opposition": ("Oposição", "oposicao", 8.0),
    "trine": ("Trígono", "trigono", 7.0),
    "square": ("Quadratura", "quadratura", 7.0),
    "sextile": ("Sextil", "sextil", 5.0),
}

MESES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def formatar_grau(posicao: float) -> str:
    """15.456 -> "15°27'"."""
    graus = int(posicao)
    minutos = int(round((posicao - graus) * 60))
    if minutos == 60:
        graus, minutos = graus + 1, 0
    return f"{graus}°{minutos:02d}'"
