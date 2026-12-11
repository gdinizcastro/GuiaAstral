"""Busca de cidades no GeoNames (latitude, longitude e fuso horário)."""

from __future__ import annotations

import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache

import httpx

URL_GEONAMES = "https://secure.geonames.org"


class ErroCidade(Exception):
    pass


@dataclass(frozen=True)
class Cidade:
    geonames_id: int
    nome: str
    estado: str
    pais: str
    lat: float
    lng: float
    fuso: str

    @property
    def descricao(self) -> str:
        partes = [self.nome, self.estado, self.pais]
        return ", ".join(p for p in partes if p)

    def como_dict(self) -> dict:
        dados = asdict(self)
        dados["descricao"] = self.descricao
        return dados


def _de_resultado(item: dict) -> Cidade:
    fuso = (item.get("timezone") or {}).get("timeZoneId")
    if not fuso:
        raise ErroCidade(f"GeoNames não informou o fuso de {item.get('name')}")
    return Cidade(
        geonames_id=int(item["geonameId"]),
        # "name" vem traduzido (lang=pt) e às vezes é um apelido estranho
        # ("Campinas e Região"); o nome oficial fica em "toponymName".
        nome=item.get("toponymName") or item.get("name", ""),
        estado=item.get("adminName1", ""),
        pais=item.get("countryName", ""),
        lat=float(item["lat"]),
        lng=float(item["lng"]),
        fuso=fuso,
    )


def _chamar(caminho: str, usuario: str, **parametros) -> dict:
    if not usuario:
        raise ErroCidade("GEONAMES_USUARIO não configurado")
    try:
        resposta = httpx.get(
            f"{URL_GEONAMES}/{caminho}",
            params={**parametros, "username": usuario},
            timeout=10,
        )
        resposta.raise_for_status()
        dados = resposta.json()
    except (httpx.HTTPError, ValueError) as e:
        raise ErroCidade(f"falha ao falar com o GeoNames: {e!r}") from e
    if "status" in dados:  # o GeoNames devolve erros assim, com HTTP 200
        raise ErroCidade(dados["status"].get("message", "erro no GeoNames"))
    return dados


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


@lru_cache(maxsize=2048)
def buscar_cidades(texto: str, usuario: str, pais: str = "", limite: int = 8) -> tuple[Cidade, ...]:
    """Sugestões de cidades enquanto a pessoa digita."""
    texto = texto.strip()
    if len(texto) < 2:
        return ()
    parametros = {
        "name_startsWith": texto,
        "featureClass": "P",
        "maxRows": limite * 2,
        "orderby": "population",
        "style": "FULL",
        "lang": "pt",
    }
    if pais:
        parametros["country"] = pais
    dados = _chamar("searchJSON", usuario, **parametros)
    cidades = []
    for item in dados.get("geonames", []):
        try:
            cidades.append(_de_resultado(item))
        except (ErroCidade, KeyError, ValueError):
            continue
    # O GeoNames também acha cidades por nomes alternativos (buscar "Campinas" traz
    # Araranguá). Ficam primeiro as que começam com o que a pessoa digitou.
    busca = _normalizar(texto)
    cidades.sort(key=lambda c: not _normalizar(c.nome).startswith(busca))
    unicas, vistas = [], set()
    for c in cidades:  # a ordem do GeoNames já é por população
        if c.descricao not in vistas:
            vistas.add(c.descricao)
            unicas.append(c)
    return tuple(unicas[:limite])


@lru_cache(maxsize=4096)
def cidade_por_id(geonames_id: int, usuario: str) -> Cidade:
    """Dados completos de uma cidade escolhida no formulário."""
    dados = _chamar("getJSON", usuario, geonameId=geonames_id, lang="pt")
    return _de_resultado(dados)
