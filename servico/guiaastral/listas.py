"""Contatos na Brevo: clientes (todo mundo que compra) e inscritos do "Receba todo dia"."""

from __future__ import annotations

import logging

import httpx

from .config import Config
from .gratis import URL_CONTATOS_BREVO, tentativas_de_atributos

log = logging.getLogger("guiaastral.listas")


def adicionar_contato(config: Config, lista: int, email: str, nome: str = "") -> bool:
    """Põe o email na lista da Brevo sem duplicar (updateEnabled atualiza se já existe).

    Se a Brevo recusar o atributo de nome, tenta o padrão (FIRSTNAME) e por fim só o email.
    Devolve True se deu certo. Nunca levanta erro: quem chama não pode quebrar por causa disso.
    """
    if not (config.brevo_chave_api and lista and email):
        return False
    cabecalhos = {"api-key": config.brevo_chave_api, "accept": "application/json"}
    for atributos in tentativas_de_atributos(config, {"nome": nome}):
        corpo: dict = {"email": email, "listIds": [lista], "updateEnabled": True}
        if atributos:
            corpo["attributes"] = atributos
        try:
            r = httpx.post(URL_CONTATOS_BREVO, json=corpo, headers=cabecalhos, timeout=20)
        except httpx.HTTPError as e:
            log.warning("Brevo (lista %s) sem resposta: %r", lista, e)
            return False
        if r.status_code < 300:
            return True
        log.warning("Brevo recusou o contato na lista %s (%s): %s", lista, r.status_code, r.text[:300])
        if r.status_code != 400:
            return False
    return False


def remover_contato(config: Config, lista: int, email: str) -> bool:
    if not (config.brevo_chave_api and lista and email):
        return False
    try:
        r = httpx.post(
            f"{URL_CONTATOS_BREVO}/lists/{lista}/contacts/remove",
            json={"emails": [email]},
            headers={"api-key": config.brevo_chave_api, "accept": "application/json"},
            timeout=20,
        )
    except httpx.HTTPError as e:
        log.warning("Brevo (remover da lista %s) sem resposta: %r", lista, e)
        return False
    return r.status_code < 300
