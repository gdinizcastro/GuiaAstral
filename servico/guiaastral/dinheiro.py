"""Mapa do Dinheiro: uma leitura do mapa natal voltada à relação da pessoa com dinheiro e trabalho.

Olha para as casas ligadas a recursos (2, 6, 8 e 10), para o regente da casa 2, para
Vênus, Júpiter e Saturno e para a Parte da Fortuna. Precisa da hora de nascimento: sem
ela não há casas nem Parte da Fortuna, e a leitura perde o sentido.

É uma leitura simbólica, para autoconhecimento. Não promete ganhos e não é
aconselhamento financeiro ou de investimentos (o PDF diz isso com todas as letras).

O PDF usa textos próprios, na pasta PASTA_TEXTOS/dinheiro/:

    dinheiro/introducao/o-que-e-mapa-do-dinheiro.md, como-ler.md, caminhos.md
    dinheiro/perfil/terra.md              (o estilo geral: fogo, terra, ar, agua)
    dinheiro/casa2-signo/touro.md         (como você ganha e cuida do que é seu)
    dinheiro/regente-casa2/casa-05.md     (de onde o dinheiro tende a vir)
    dinheiro/planeta-casa2/jupiter.md     (planetas que moram na casa 2, se houver)
    dinheiro/venus-signo/libra.md         (o que você valoriza e como gasta)
    dinheiro/jupiter-casa/casa-10.md      (onde as oportunidades aparecem)
    dinheiro/saturno-casa/casa-02.md      (onde o dinheiro pede paciência)
    dinheiro/casa6-signo/virgem.md        (trabalho do dia a dia)
    dinheiro/casa10-signo/capricornio.md  (carreira e vocação)
    dinheiro/casa8-signo/escorpiao.md     (parcerias, dívidas e recursos compartilhados)
    dinheiro/fortuna-casa/casa-07.md      (onde a vida flui com mais facilidade)
    dinheiro/encerramento/despedida.md
"""

from __future__ import annotations

from dataclasses import dataclass

from .calculo import DadosNascimento, ErroDados, Mapa, Posicao, _posicao, _sujeito, calcular_mapa
from .traducoes import PLANETAS, SIGNOS, formatar_grau

# Regentes modernos (os mais usados no Brasil): chave do signo -> atributo do planeta
REGENTES = {
    "aries": "mars", "touro": "venus", "gemeos": "mercury", "cancer": "moon",
    "leao": "sun", "virgem": "mercury", "libra": "venus", "escorpiao": "pluto",
    "sagitario": "jupiter", "capricornio": "saturn", "aquario": "uranus", "peixes": "neptune",
}

# Os quatro caminhos do dinheiro (casas)
CAMINHOS = {
    2: "Talentos e recursos próprios",
    6: "Trabalho do dia a dia",
    10: "Carreira e reconhecimento",
    8: "Parcerias e recursos compartilhados",
}

# Peso de cada planeta numa casa para medir a força de um caminho
PESO_PLANETA = {
    "jupiter": 3.0, "venus": 2.5, "sun": 2.5, "moon": 1.5, "mercury": 1.5,
    "mars": 1.5, "saturn": 1.5, "uranus": 1.0, "neptune": 1.0, "pluto": 1.0,
}

ELEMENTOS = {"Fogo": "fogo", "Terra": "terra", "Ar": "ar", "Água": "agua"}
NOMES_PERFIL = {
    "fogo": "Perfil Fogo: quem ganha pela iniciativa",
    "terra": "Perfil Terra: quem constrói passo a passo",
    "ar": "Perfil Ar: quem prospera pelas ideias e contatos",
    "agua": "Perfil Água: quem prospera pela intuição e pelo cuidado",
}


@dataclass
class Caminho:
    casa: int
    nome: str
    signo: str  # signo na cúspide da casa
    planetas: list[Posicao]
    intensidade: int  # 35 a 100, em relação ao caminho mais forte


@dataclass
class Cuspide:
    casa: int
    signo: str
    signo_chave: str
    signo_simbolo: str
    elemento: str
    grau: str


@dataclass
class MapaDinheiro:
    mapa: Mapa
    cuspides: dict[int, Cuspide]  # casas 2, 6, 8 e 10
    regente_casa2: Posicao
    planetas_casa2: list[Posicao]
    fortuna: Posicao
    caminhos: list[Caminho]  # do mais forte para o mais fraco
    perfil: str  # chave do elemento: fogo, terra, ar, agua
    elementos: dict[str, int]  # porcentagens nos pontos ligados ao dinheiro

    @property
    def dados(self) -> DadosNascimento:
        return self.mapa.dados

    def planeta(self, atributo: str) -> Posicao:
        return self.mapa.planeta(atributo)

    @property
    def nome_perfil(self) -> str:
        return NOMES_PERFIL[self.perfil]

    @property
    def primeiro_nome(self) -> str:
        partes = self.dados.nome.split()
        return partes[0] if partes else self.dados.nome


def chave_casa(grupo: str, casa: int) -> str:
    return f"dinheiro/{grupo}/casa-{casa:02d}"


def _cuspide(casa: int, ponto) -> Cuspide:
    nome, chave, elemento, _, simbolo = SIGNOS[ponto.sign]
    return Cuspide(casa, nome, chave, simbolo, elemento, formatar_grau(ponto.position))


def _caminhos(mapa: Mapa, cuspides: dict[int, Cuspide], fortuna: Posicao) -> list[Caminho]:
    pontos: dict[int, float] = {}
    for casa in CAMINHOS:
        total = 1.0
        for p in mapa.planetas:
            if p.casa == casa:
                total += PESO_PLANETA[p.atributo]
        if fortuna.casa == casa:
            total += 2.5
        regente = mapa.planeta(REGENTES[cuspides[casa].signo_chave])
        if regente.casa in (1, 4, 7, 10):  # regente numa casa angular dá força à área
            total += 1.0
        pontos[casa] = total
    maximo = max(pontos.values())
    ordem = sorted(CAMINHOS, key=lambda c: (-pontos[c], list(CAMINHOS).index(c)))
    return [
        Caminho(
            casa=c,
            nome=CAMINHOS[c],
            signo=cuspides[c].signo,
            planetas=[p for p in mapa.planetas if p.casa == c],
            intensidade=max(35, int(round(pontos[c] * 100 / maximo))),
        )
        for c in ordem
    ]


def _perfil(mapa: Mapa, cuspides: dict[int, Cuspide], regente: Posicao, fortuna: Posicao) -> tuple[str, dict[str, int]]:
    pesos = [
        (cuspides[2].elemento, 2.0),
        (regente.elemento, 1.5),
        (mapa.planeta("venus").elemento, 1.5),
        (mapa.planeta("jupiter").elemento, 1.5),
        (mapa.planeta("saturn").elemento, 1.0),
        (cuspides[10].elemento, 1.5),
        (fortuna.elemento, 1.0),
    ]
    soma = {e: 0.0 for e in ELEMENTOS}
    for elemento, peso in pesos:
        soma[elemento] += peso
    total = sum(soma.values())
    porcentagens = {e: round(v * 100 / total) for e, v in soma.items()}
    # Empate: vale o elemento da casa 2, depois a ordem Fogo, Terra, Ar, Água
    primeiro = cuspides[2].elemento
    vencedor = max(soma, key=lambda e: (soma[e], e == primeiro))
    return ELEMENTOS[vencedor], porcentagens


def calcular_dinheiro(dados: DadosNascimento) -> MapaDinheiro:
    if not dados.hora_conhecida:
        raise ErroDados("O Mapa do Dinheiro precisa da hora de nascimento.")
    mapa = calcular_mapa(dados)
    sujeito = mapa.sujeito
    cuspides = {
        2: _cuspide(2, sujeito.second_house),
        6: _cuspide(6, sujeito.sixth_house),
        8: _cuspide(8, sujeito.eighth_house),
        10: _cuspide(10, sujeito.tenth_house),
    }
    # A Parte da Fortuna (fórmula diurna ou noturna, conforme o Sol esteja acima ou abaixo do horizonte)
    extra = _sujeito(
        dados, dados.hora, dados.minuto,
        ["Sun", "Moon", "Ascendant", "Medium_Coeli", "Descendant", "Imum_Coeli", "Pars_Fortunae"],
    )
    fortuna = _posicao("pars_fortunae", "Parte da Fortuna", "fortuna", "⊗", extra.pars_fortunae, True)
    regente = mapa.planeta(REGENTES[cuspides[2].signo_chave])
    planetas_casa2 = [p for p in mapa.planetas if p.casa == 2]
    perfil, elementos = _perfil(mapa, cuspides, regente, fortuna)
    return MapaDinheiro(
        mapa=mapa,
        cuspides=cuspides,
        regente_casa2=regente,
        planetas_casa2=planetas_casa2,
        fortuna=fortuna,
        caminhos=_caminhos(mapa, cuspides, fortuna),
        perfil=perfil,
        elementos=elementos,
    )


def chaves_dinheiro() -> list[str]:
    """Lista completa de textos que o PDF do Mapa do Dinheiro pode usar."""
    chaves = [
        "dinheiro/introducao/o-que-e-mapa-do-dinheiro",
        "dinheiro/introducao/como-ler",
        "dinheiro/introducao/caminhos",
        "dinheiro/encerramento/despedida",
    ]
    chaves += [f"dinheiro/perfil/{e}" for e in ELEMENTOS.values()]
    signos = [s[1] for s in SIGNOS.values()]
    for grupo in ("casa2-signo", "venus-signo", "casa6-signo", "casa10-signo", "casa8-signo"):
        chaves += [f"dinheiro/{grupo}/{s}" for s in signos]
    chaves += [f"dinheiro/planeta-casa2/{p[1]}" for p in PLANETAS.values()]
    for grupo in ("regente-casa2", "jupiter-casa", "saturno-casa", "fortuna-casa"):
        chaves += [chave_casa(grupo, c) for c in range(1, 13)]
    return chaves
