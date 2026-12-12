"""Busca de cidades no GeoNames (latitude, longitude e fuso horário)."""

from __future__ import annotations

import json
import logging
import time
import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import httpx

log = logging.getLogger("guiaastral.cidades")

URL_GEONAMES = "https://secure.geonames.org"
# Plano B quando o GeoNames falha (limite de uso, fora do ar). Os ids do Open-Meteo
# são os mesmos do GeoNames, então a cidade escolhida continua valendo no pedido.
URL_OPEN_METEO = "https://geocoding-api.open-meteo.com/v1"
VALIDADE_CACHE = 30 * 24 * 3600  # buscas repetidas não gastam o limite do GeoNames

_pasta_cache: Path | None = None


def configurar_cache(pasta: Path | None) -> None:
    """Liga o cache em disco (sobrevive a reinícios do serviço)."""
    global _pasta_cache
    _pasta_cache = pasta
    if pasta:
        pasta.mkdir(parents=True, exist_ok=True)


def _arquivo(nome: str) -> Path | None:
    return _pasta_cache / nome if _pasta_cache else None


def _ler_cache(nome: str):
    arq = _arquivo(nome)
    try:
        return json.loads(arq.read_text(encoding="utf-8")) if arq and arq.exists() else None
    except (OSError, ValueError):
        return None


def _gravar_cache(nome: str, dados) -> None:
    arq = _arquivo(nome)
    if not arq:
        return
    try:
        tmp = arq.with_suffix(".tmp")
        tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        tmp.replace(arq)
    except OSError as e:
        log.warning("não consegui gravar o cache de cidades: %s", e)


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


def _buscar_geonames(texto: str, usuario: str, pais: str, limite: int) -> tuple[Cidade, ...]:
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


def _de_open_meteo(item: dict) -> Cidade:
    if not item.get("timezone"):
        raise ErroCidade(f"sem fuso para {item.get('name')}")
    return Cidade(
        geonames_id=int(item["id"]),
        nome=item.get("name", ""),
        estado=item.get("admin1", ""),
        pais=item.get("country", ""),
        lat=float(item["latitude"]),
        lng=float(item["longitude"]),
        fuso=item["timezone"],
    )


def _buscar_open_meteo(texto: str, pais: str, limite: int) -> tuple[Cidade, ...]:
    try:
        r = httpx.get(
            f"{URL_OPEN_METEO}/search",
            params={"name": texto, "count": 20, "language": "pt", "format": "json"},
            timeout=10,
        )
        r.raise_for_status()
        itens = r.json().get("results", [])
    except (httpx.HTTPError, ValueError) as e:
        raise ErroCidade(f"falha ao falar com o Open-Meteo: {e!r}") from e
    cidades = []
    for item in itens:
        if pais and item.get("country_code", "").upper() != pais:
            continue
        try:
            cidades.append(_de_open_meteo(item))
        except (ErroCidade, KeyError, ValueError):
            continue
    return tuple(cidades[:limite])


def _lembrar(cidades: tuple[Cidade, ...]) -> None:
    """Guarda cada cidade vista por id: o pedido só manda o id, e assim ele
    funciona mesmo se o GeoNames estiver fora do ar na hora da compra."""
    if not _pasta_cache or not cidades:
        return
    por_id = _ler_cache("cidades-por-id.json") or {}
    for c in cidades:
        por_id[str(c.geonames_id)] = c.como_dict()
    _gravar_cache("cidades-por-id.json", por_id)


def _de_dict(d: dict) -> Cidade:
    return Cidade(**{k: d[k] for k in ("geonames_id", "nome", "estado", "pais", "lat", "lng", "fuso")})


@lru_cache(maxsize=2048)
def _buscar_memoria(texto: str, usuario: str, pais: str, limite: int) -> tuple[Cidade, ...]:
    chave = f"{_normalizar(texto)}|{pais}|{limite}"
    em_disco = (_ler_cache("buscas.json") or {}).get(chave)
    if em_disco and time.time() - em_disco["quando"] < VALIDADE_CACHE:
        return tuple(_de_dict(d) for d in em_disco["cidades"])
    try:
        cidades = _buscar_geonames(texto, usuario, pais, limite)
    except ErroCidade as e:
        log.warning("GeoNames falhou (%s); tentando o Open-Meteo", e)
        if em_disco:  # resultado velho é melhor que nenhum
            return tuple(_de_dict(d) for d in em_disco["cidades"])
        cidades = _buscar_open_meteo(texto, pais, limite)
        if not cidades:
            raise
        _lembrar(cidades)
        return cidades  # sem gravar a busca: quando o GeoNames voltar, ele assume
    if cidades:
        buscas = _ler_cache("buscas.json") or {}
        if len(buscas) > 5000:  # tira as mais antigas
            for k in sorted(buscas, key=lambda k: buscas[k]["quando"])[:1000]:
                del buscas[k]
        buscas[chave] = {"quando": time.time(), "cidades": [c.como_dict() for c in cidades]}
        _gravar_cache("buscas.json", buscas)
        _lembrar(cidades)
    return cidades


def buscar_cidades(texto: str, usuario: str, pais: str = "", limite: int = 8) -> tuple[Cidade, ...]:
    """Sugestões de cidades enquanto a pessoa digita."""
    texto = texto.strip()
    if len(texto) < 2:
        return ()
    return _buscar_memoria(texto, usuario, pais, limite)


buscar_cidades.cache_clear = _buscar_memoria.cache_clear  # type: ignore[attr-defined]


@lru_cache(maxsize=4096)
def cidade_por_id(geonames_id: int, usuario: str) -> Cidade:
    """Dados completos de uma cidade escolhida no formulário."""
    guardada = (_ler_cache("cidades-por-id.json") or {}).get(str(geonames_id))
    if guardada:
        return _de_dict(guardada)
    cidade = _de_resultado(_chamar("getJSON", usuario, geonameId=geonames_id, lang="pt"))
    _lembrar((cidade,))
    return cidade
