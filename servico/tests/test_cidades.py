import pytest

from guiaastral import cidades


@pytest.fixture(autouse=True)
def _sem_cache_em_disco():
    cidades.configurar_cache(None)
    cidades.buscar_cidades.cache_clear()
    cidade_por_id_limpa = cidades.cidade_por_id.cache_clear
    cidade_por_id_limpa()
    yield
    cidades.configurar_cache(None)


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


def test_geonames_fora_usa_open_meteo(monkeypatch):
    def falha(*a, **k):
        raise cidades.ErroCidade("limite estourado")

    monkeypatch.setattr(cidades, "_chamar", falha)
    om = (cidades.Cidade(3448439, "São Paulo", "São Paulo", "Brasil", -23.5, -46.6, "America/Sao_Paulo"),)
    monkeypatch.setattr(cidades, "_buscar_open_meteo", lambda *a, **k: om)
    assert cidades.buscar_cidades("sao paulo", "usuario") == om


def test_cache_em_disco_serve_quando_tudo_falha(monkeypatch, tmp_path):
    cidades.configurar_cache(tmp_path)
    monkeypatch.setattr(cidades, "_chamar", lambda *a, **k: {"geonames": [_item(3, "Recife", "Recife", "Pernambuco")]})
    primeira = cidades.buscar_cidades("recife", "usuario")
    assert len(primeira) == 1

    def falha(*a, **k):
        raise cidades.ErroCidade("fora do ar")

    monkeypatch.setattr(cidades, "_chamar", falha)
    monkeypatch.setattr(cidades, "_buscar_open_meteo", falha)
    cidades.buscar_cidades.cache_clear()  # simula reinício do serviço
    cidades.cidade_por_id.cache_clear()
    assert cidades.buscar_cidades("Recife", "usuario") == primeira
    assert cidades.cidade_por_id(3, "usuario") == primeira[0]
