"""O baralho do GuiaAstral: 78 cartas com ilustrações originais, desenhadas em SVG.

Nada aqui copia um baralho existente (nem o Rider-Waite-Smith): cada carta é um desenho
geométrico próprio, nas cores da marca (azul-noite e dourado). Cada arcano maior leva a
correspondência astrológica clássica (Golden Dawn), que liga o Tarot ao mapa astral.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

OURO = "#c9a35c"
OURO_CLARO = "#e6cf9a"
NOITE = "#1c2436"
NOITE_2 = "#2b3550"

NAIPES = {
    "bastoes": ("Bastões", "Fogo", "♈ ♌ ♐", "ação, energia, vontade e criatividade"),
    "copas": ("Copas", "Água", "♋ ♏ ♓", "emoções, vínculos, intuição e afeto"),
    "espadas": ("Espadas", "Ar", "♊ ♎ ♒", "mente, palavras, decisões e verdade"),
    "ouros": ("Ouros", "Terra", "♉ ♍ ♑", "dinheiro, trabalho, corpo e segurança"),
}

ROMANOS = ["0", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI",
           "XVII", "XVIII", "XIX", "XX", "XXI"]

# (slug, nome, correspondência astrológica)
MAIORES = [
    ("louco", "O Louco", "Urano (Ar)"),
    ("mago", "O Mago", "Mercúrio"),
    ("sacerdotisa", "A Sacerdotisa", "Lua"),
    ("imperatriz", "A Imperatriz", "Vênus"),
    ("imperador", "O Imperador", "Áries"),
    ("hierofante", "O Hierofante", "Touro"),
    ("enamorados", "Os Enamorados", "Gêmeos"),
    ("carro", "O Carro", "Câncer"),
    ("forca", "A Força", "Leão"),
    ("eremita", "O Eremita", "Virgem"),
    ("roda-da-fortuna", "A Roda da Fortuna", "Júpiter"),
    ("justica", "A Justiça", "Libra"),
    ("enforcado", "O Enforcado", "Netuno (Água)"),
    ("morte", "A Morte", "Escorpião"),
    ("temperanca", "A Temperança", "Sagitário"),
    ("diabo", "O Diabo", "Capricórnio"),
    ("torre", "A Torre", "Marte"),
    ("estrela", "A Estrela", "Aquário"),
    ("lua", "A Lua", "Peixes"),
    ("sol", "O Sol", "Sol"),
    ("julgamento", "O Julgamento", "Plutão (Fogo)"),
    ("mundo", "O Mundo", "Saturno"),
]

NUMEROS = ["Ás", "Dois", "Três", "Quatro", "Cinco", "Seis", "Sete", "Oito", "Nove", "Dez"]
FIGURAS = [("pajem", "Pajem"), ("cavaleiro", "Cavaleiro"), ("rainha", "Rainha"), ("rei", "Rei")]
NUMEROS_SLUG = ["as", "dois", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez"]


@dataclass(frozen=True)
class Carta:
    slug: str
    nome: str
    arcano: str  # "maior" ou "menor"
    naipe: str | None  # slug do naipe
    numero: int  # maior: 0-21; menor: 1-10 (11-14 = pajem, cavaleiro, rainha, rei)
    astro: str  # correspondência astrológica (maiores) ou elemento (menores)

    @property
    def rotulo_naipe(self) -> str:
        return NAIPES[self.naipe][0] if self.naipe else "Arcano Maior"


def _montar() -> list[Carta]:
    cartas = [
        Carta(slug, nome, "maior", None, i, astro) for i, (slug, nome, astro) in enumerate(MAIORES)
    ]
    for naipe, (rotulo, elemento, _signos, _tema) in NAIPES.items():
        genero_de = "de"
        for n in range(10):
            cartas.append(
                Carta(f"{NUMEROS_SLUG[n]}-{naipe}", f"{NUMEROS[n]} {genero_de} {rotulo}", "menor", naipe, n + 1, elemento)
            )
        for k, (slug, nome) in enumerate(FIGURAS):
            cartas.append(Carta(f"{slug}-{naipe}", f"{nome} {genero_de} {rotulo}", "menor", naipe, 11 + k, elemento))
    return cartas


BARALHO: list[Carta] = _montar()
POR_SLUG = {c.slug: c for c in BARALHO}


def carta(slug: str) -> Carta:
    return POR_SLUG[slug]


# ---------------------------------------------------------------- desenhos

def _tr(corpo: str, x: float, y: float, esc: float = 1.0) -> str:
    return f'<g transform="translate({x:g} {y:g}) scale({esc:g})">{corpo}</g>'


def _estrela(cx: float, cy: float, r: float, pontas: int = 8, razao: float = 0.42) -> str:
    pts = []
    for i in range(pontas * 2):
        ang = math.pi * i / pontas - math.pi / 2
        rr = r if i % 2 == 0 else r * razao
        pts.append(f"{cx + rr * math.cos(ang):.1f},{cy + rr * math.sin(ang):.1f}")
    return f'<polygon points="{" ".join(pts)}"/>'


def _pentagrama(cx: float, cy: float, r: float, invertido: bool = False) -> str:
    base = math.pi / 2 if invertido else -math.pi / 2
    pts = [(cx + r * math.cos(base + 2 * math.pi * i / 5), cy + r * math.sin(base + 2 * math.pi * i / 5)) for i in range(5)]
    ordem = [0, 2, 4, 1, 3, 0]
    return f'<path d="M{" L".join(f"{pts[i][0]:.1f} {pts[i][1]:.1f}" for i in ordem)}Z"/>'


def _raios(cx: float, cy: float, r1: float, r2: float, n: int) -> str:
    linhas = []
    for i in range(n):
        a = 2 * math.pi * i / n
        linhas.append(f"M{cx + r1 * math.cos(a):.1f} {cy + r1 * math.sin(a):.1f}L{cx + r2 * math.cos(a):.1f} {cy + r2 * math.sin(a):.1f}")
    return f'<path d="{"".join(linhas)}"/>'


def _lua_crescente(cx: float, cy: float, r: float) -> str:
    return f'<path d="M{cx} {cy - r}A{r} {r} 0 1 0 {cx} {cy + r}A{r * 0.72:.1f} {r * 0.85:.1f} 0 1 1 {cx} {cy - r}Z"/>'


def _desenho_maior(slug: str) -> str:
    """Desenho central de cada arcano maior (traço dourado, em torno de 150,250)."""
    d = {
        "louco": '<path d="M150 250a8 8 0 1 1 8 8a18 18 0 1 1-18-18a28 28 0 1 1 28 28a38 38 0 1 1-38-38a48 48 0 1 1 48 48"/>'
                 '<circle cx="150" cy="250" r="3" fill="CUR"/><path d="M95 330l55-30 60 20"/>' + _estrela(205, 175, 14, 4),
        "mago": '<path d="M110 190c0-22 40-22 40 0s40 22 40 0-40-22-40 0-40 22-40 0z"/><path d="M150 225v120M136 345h28"/>'
                '<circle cx="150" cy="212" r="3" fill="CUR"/><path d="M105 300h90M105 300l-8 30h16zM195 300l-8 30h16z"/>',
        "sacerdotisa": '<rect x="98" y="170" width="22" height="190"/><rect x="180" y="170" width="22" height="190"/>'
                       + _lua_crescente(150, 250, 36) + '<circle cx="150" cy="250" r="9" fill="CUR"/>',
        "imperatriz": '<circle cx="150" cy="235" r="34"/><path d="M150 269v66M122 305h56"/>'
                      + "".join(f'<circle cx="{150 + 52 * math.cos(math.radians(-90 + 36 * k)):.1f}" cy="{235 + 52 * math.sin(math.radians(-90 + 36 * k)):.1f}" r="3" fill="CUR"/>' for k in range(-4, 5)),
        "imperador": '<path d="M105 215c-8-45 45-48 45 5 0-53 53-50 45-5"/><path d="M150 220v110"/><rect x="105" y="300" width="90" height="55"/><path d="M118 300v-14h64v14"/>',
        "hierofante": '<path d="M150 170v200M126 205h48M112 245h76M96 290h108"/><path d="M96 330l-14 42M204 330l14 42"/><circle cx="150" cy="170" r="6" fill="CUR"/>',
        "enamorados": '<circle cx="128" cy="270" r="40"/><circle cx="172" cy="270" r="40"/>' + _estrela(150, 185, 22, 12, 0.6)
                      + '<path d="M150 207v34"/>',
        "carro": '<rect x="105" y="230" width="90" height="70"/><circle cx="125" cy="318" r="18"/><circle cx="175" cy="318" r="18"/>'
                 '<path d="M105 230l-8-44h106l-8 44"/>' + _estrela(150, 258, 14, 5),
        "forca": '<circle cx="150" cy="260" r="38"/>' + _raios(150, 260, 46, 70, 16) + '<path d="M104 175c0-22 46-22 46 0s46 22 46 0-46-22-46 0-46 22-46 0z" transform="translate(0 -12)"/>',
        "eremita": '<path d="M150 170v220"/><path d="M122 235l28-35 28 35v60h-56z"/>' + _estrela(150, 262, 18, 6, 0.5) + '<path d="M118 295h64"/>',
        "roda-da-fortuna": '<circle cx="150" cy="250" r="70"/><circle cx="150" cy="250" r="26"/>' + _raios(150, 250, 26, 70, 8)
                           + '<circle cx="150" cy="250" r="5" fill="CUR"/>',
        "justica": '<path d="M150 170v200M95 205h110"/><path d="M95 205l-26 70h52zM205 205l-26 70h52z"/><path d="M130 370h40"/>',
        "enforcado": '<path d="M95 175h110M150 175v70"/><path d="M122 245h56l-28 80z"/><circle cx="150" cy="345" r="16"/>'
                     '<path d="M150 380v8" />' + _raios(150, 345, 24, 34, 12),
        "morte": '<path d="M105 360c0-110 40-170 105-185"/><path d="M210 175c-30 5-55 28-65 55"/><path d="M95 360h110"/>'
                 '<path d="M110 330a40 40 0 0 1 80 0"/>' + _raios(150, 330, 46, 62, 9),
        "temperanca": '<path d="M96 215h50l-6 55h-38zM154 300h50l-6 55h-38z"/><path d="M121 272c0 22 58 6 58 26"/><path d="M121 272c-10 30-18 40-18 60"/>',
        "diabo": '<circle cx="150" cy="250" r="62"/>' + _pentagrama(150, 250, 54, True)
                 + '<path d="M95 200c-10-30 10-40 20-40M205 200c10-30-10-40-20-40"/><path d="M110 330l-14 40M190 330l14 40"/>',
        "torre": '<rect x="124" y="215" width="52" height="140"/><path d="M114 215h72l-36-45z"/><path d="M200 175l-22 36 20-4-26 50"/>'
                 '<circle cx="104" cy="330" r="3" fill="CUR"/><circle cx="198" cy="320" r="3" fill="CUR"/><circle cx="92" cy="290" r="3" fill="CUR"/>',
        "estrela": _estrela(150, 235, 58, 8, 0.38) + "".join(_estrela(150 + 80 * math.cos(math.radians(a)), 235 + 80 * math.sin(math.radians(a)), 9, 5) for a in (-160, -125, -55, -20, 20, 160, 125))
                   + '<path d="M95 345c14-12 28 12 42 0s28 12 42 0 28 12 42 0"/>',
        "lua": _lua_crescente(150, 225, 46) + '<path d="M100 330v-60h30v60M170 330v-60h30v60"/><path d="M105 300l45-18 45 18"/>'
               '<path d="M150 285c-12 20-12 40 0 55"/>' + '<circle cx="150" cy="360" r="3" fill="CUR"/>',
        "sol": '<circle cx="150" cy="250" r="38"/>' + _raios(150, 250, 48, 80, 20)
               + '<circle cx="138" cy="242" r="3" fill="CUR"/><circle cx="162" cy="242" r="3" fill="CUR"/><path d="M136 262c8 9 20 9 28 0"/>',
        "julgamento": '<path d="M110 200l80-26v66z"/><path d="M190 207l-15 8M190 220l-17 0M190 233l-15-8"/>'
                      + _raios(150, 290, 40, 62, 14) + '<rect x="108" y="305" width="30" height="55"/><rect x="162" y="305" width="30" height="55"/>',
        "mundo": '<ellipse cx="150" cy="250" rx="62" ry="92"/><ellipse cx="150" cy="250" rx="48" ry="78"/>'
                 '<path d="M150 205l-12 20 12 12 12-12zM150 237v38M150 275l-14 24M150 275l14 24"/>'
                 + _estrela(100, 160, 8, 4) + _estrela(200, 160, 8, 4) + _estrela(100, 340, 8, 4) + _estrela(200, 340, 8, 4),
    }
    return d[slug].replace("CUR", OURO)


def _simbolo_naipe(naipe: str, esc: float = 1.0) -> str:
    """Símbolo do naipe, desenhado em torno de (0,0), altura aproximada de 60."""
    if naipe == "bastoes":
        corpo = ('<path d="M0 -30V30"/><path d="M0 -12c-14-6-16-18-10-24M0 -12c14-6 16-18 10-24M0 6c-12-5-14-14-9-19M0 6c12-5 14-14 9-19"/>')
    elif naipe == "copas":
        corpo = '<path d="M-22 -28h44c0 24-10 36-22 38-12-2-22-14-22-38zM0 10v24M-14 34h28"/>'
    elif naipe == "espadas":
        corpo = '<path d="M0 -34l8 10v44h-16v-44zM-16 14h32M0 14v24"/>'
    else:
        corpo = '<circle r="26"/>' + _pentagrama(0, 0, 20)
    return f'<g transform="scale({esc:g})">{corpo}</g>'


# Posições dos símbolos nas cartas numeradas (área central 300x500)
_POSICOES = {
    2: [(150, 185), (150, 315)],
    3: [(150, 175), (150, 250), (150, 325)],
    4: [(110, 195), (190, 195), (110, 305), (190, 305)],
    5: [(110, 195), (190, 195), (150, 250), (110, 305), (190, 305)],
    6: [(110, 185), (190, 185), (110, 250), (190, 250), (110, 315), (190, 315)],
    7: [(110, 185), (190, 185), (150, 218), (110, 250), (190, 250), (110, 315), (190, 315)],
    8: [(110, 180), (190, 180), (110, 233), (190, 233), (110, 285), (190, 285), (110, 338), (190, 338)],
    9: [(110, 175), (190, 175), (110, 225), (190, 225), (150, 250), (110, 275), (190, 275), (110, 325), (190, 325)],
    10: [(110, 170), (190, 170), (150, 200), (110, 235), (190, 235), (110, 270), (190, 270), (150, 300), (110, 335), (190, 335)],
}


def _coroa(pontas: int, y: float = 168) -> str:
    larg = 70
    x0 = 150 - larg / 2
    passo = larg / (pontas - 1)
    pts = [f"{x0:.1f},{y + 26}"]
    for i in range(pontas):
        pts.append(f"{x0 + passo * i:.1f},{y}")
        if i < pontas - 1:
            pts.append(f"{x0 + passo * i + passo / 2:.1f},{y + 14}")
    pts.append(f"{x0 + larg:.1f},{y + 26}")
    return f'<polygon points="{" ".join(pts)}"/>'


def _desenho_menor(c: Carta) -> str:
    naipe = c.naipe
    if c.numero == 1:
        return _tr(_simbolo_naipe(naipe, 2.1), 150, 255) + _raios(150, 255, 105, 118, 24).replace("<path", '<path opacity=".7"')
    if c.numero <= 10:
        esc = {2: 0.95, 3: 0.95, 4: 0.9, 5: 0.85, 6: 0.8, 7: 0.75, 8: 0.68, 9: 0.62, 10: 0.58}[c.numero]
        return "".join(_tr(_simbolo_naipe(naipe, esc), x, y) for x, y in _POSICOES[c.numero])
    k = c.numero - 11  # 0 pajem, 1 cavaleiro, 2 rainha, 3 rei
    coroa = [_coroa(3), '<path d="M120 190l30-26 30 26-30 22z"/>', _coroa(4), _coroa(5)][k]
    if k == 0:
        coroa = '<path d="M122 192l28-30 28 30-28 26z"/>'
    elif k == 1:
        coroa = '<path d="M112 200h76l-38-40z"/><path d="M150 160v-18"/>'
    return coroa + _tr(_simbolo_naipe(naipe, 1.7), 150, 295) + f'<circle cx="150" cy="295" r="68" opacity=".5"/>'


def _numeral_menor(c: Carta) -> str:
    if c.numero <= 10:
        return str(c.numero) if c.numero > 1 else "Ás"
    return {11: "Pajem", 12: "Cavaleiro", 13: "Rainha", 14: "Rei"}[c.numero]


def svg_carta(c: Carta) -> str:
    """SVG completo (300x500) da carta."""
    if c.arcano == "maior":
        topo = ROMANOS[c.numero]
        desenho = '<g transform="translate(150 250) scale(1.2) translate(-150 -250)">' + _desenho_maior(c.slug) + "</g>"
        base = c.nome.upper()
        sub = c.astro
    else:
        topo = _numeral_menor(c)
        desenho = _desenho_menor(c)
        base = c.nome.upper()
        sub = f"{NAIPES[c.naipe][1]}"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 500" width="300" height="500">'
                f'<rect width="300" height="500" rx="18" fill="{NOITE}"/>'
        f'<rect x="10" y="10" width="280" height="480" rx="12" fill="none" stroke="{OURO}" stroke-width="2.5"/>'
        f'<rect x="18" y="18" width="264" height="464" rx="8" fill="none" stroke="{OURO}" stroke-width="0.8" opacity=".7"/>'
        f'<g fill="none" stroke="{OURO_CLARO}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
        f'<text x="150" y="62" text-anchor="middle" font-family="DejaVu Serif, serif" font-size="26" fill="{OURO}" stroke="none">{topo}</text>'
        f'<path d="M95 78h110" stroke="{OURO}" stroke-width="1"/>'
        f'{desenho}'
        f'<path d="M95 418h110" stroke="{OURO}" stroke-width="1"/>'
        f'<text x="150" y="448" text-anchor="middle" font-family="DejaVu Serif, serif" font-size="15" letter-spacing="2" fill="{OURO}" stroke="none">{base}</text>'
        f'<text x="150" y="468" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-size="12.5" fill="{OURO_CLARO}" stroke="none" opacity=".85">{sub}</text>'
        "</g></svg>"
    )
