from guiaastral import cidades


def _item(i, name, top, adm, fuso="America/Sao_Paulo"):
    return {"geonameId": i, "name": name, "toponymName": top, "adminName1": adm,
            "countryName": "Brasil", "lat": "-22.9", "lng": "-47.06", "timezone": {"timeZoneId": fuso}}


def test_busca_usa_nome_oficial_e_tira_repetidos(monkeypatch):
    resposta = {"geonames": [
        _item(1, "Campinas e Região", "Campinas", "São Paulo"),
        _item(2, "Campinas", "Araranguá", "Santa Catarina"),
        _item(3, "Campinas", "Campinas", "Santa Catarina"),
        _item(4, "Campinas", "Campinas", "Santa Catarina"),
    ]}
    monkeypatch.setattr(cidades, "_chamar", lambda *a, **k: resposta)
    cidades.buscar_cidades.cache_clear()
    nomes = [c.descricao for c in cidades.buscar_cidades("campinas", "usuario")]
    assert nomes == [
        "Campinas, São Paulo, Brasil",
        "Campinas, Santa Catarina, Brasil",
        "Araranguá, Santa Catarina, Brasil",
    ]
