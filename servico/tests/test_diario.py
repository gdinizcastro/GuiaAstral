from datetime import date

from fastapi.testclient import TestClient

from guiaastral import api
from guiaastral.diario import Banco, calcular_ceu, montar_diario, numero_da_data, reduzir


def _banco(tmp_path):
    base = tmp_path / "diario"
    for n in range(1, 13):
        for secao in ("geral", "amor", "trabalho"):
            arq = base / "horoscopo" / secao / f"casa-{n:02d}.md"
            arq.parent.mkdir(parents=True, exist_ok=True)
            arq.write_text(f"{secao} casa {n} versão A.\n\n{secao} casa {n} versão B.\n", encoding="utf-8")
    (base / "energias").mkdir(parents=True)
    (base / "energias" / "reflexoes.md").write_text(
        "\n\n".join(f"Reflexão {i}." for i in range(1, 366)), encoding="utf-8"
    )
    return tmp_path


def test_numerologia():
    assert reduzir(29) == 2
    assert reduzir(29, mestres=True) == 11
    assert numero_da_data(date(2026, 12, 11)) == reduzir(1 + 1 + 1 + 2 + 2 + 0 + 2 + 6)


def test_lua_cheia_e_mudanca_de_signo():
    # 23/12/2026: Lua Cheia às 22h29 (horário de Brasília), Lua entra em Câncer à noite
    ceu = calcular_ceu(date(2026, 12, 23))
    assert ceu.fase == 2
    assert ceu.fase_exata[0] == 2 and ceu.fase_exata[1].startswith("22h")
    assert ceu.lua_ingresso and ceu.lua_ingresso[1] == "Can"


def test_rodizio_nao_repete_em_dias_seguidos(tmp_path):
    banco = Banco(_banco(tmp_path))
    a = banco.escolher("horoscopo/geral/casa-01", date(2026, 1, 1))
    b = banco.escolher("horoscopo/geral/casa-01", date(2026, 1, 2))
    assert a != b
    assert banco.escolher("nao/existe", date(2026, 1, 1)) is None


def test_diario_completo(tmp_path):
    r = montar_diario(date(2026, 12, 11), _banco(tmp_path))
    assert len(r["signos"]) == 12
    assert r["reflexao"] == "Reflexão 345."  # 11/12 é o dia 345 do ano
    aries = r["signos"][0]
    assert aries["chave"] == "aries" and aries["geral"].startswith("geral casa ")
    assert 11 <= aries["numero_sorte"] <= 99
    assert r["cor_semana"]["hex"].startswith("#")
    assert r["lua"]["fase"] in ("Lua Nova", "Lua Crescente", "Lua Cheia", "Lua Minguante")


def test_diario_sem_textos_nao_quebra(tmp_path):
    r = montar_diario(date(2026, 6, 1), tmp_path)
    assert r["reflexao"] is None and r["signos"][5]["geral"] is None
    assert "energias/reflexoes" in r["textos_faltando"]


def test_rota_diario():
    cliente = TestClient(api.app)
    r = cliente.get("/diario", params={"data": "2026-12-11"})
    assert r.status_code == 200
    assert r.json()["data"] == "2026-12-11"
    assert cliente.get("/diario", params={"data": "1990-01-01"}).status_code == 422
    assert cliente.get("/diario", params={"data": "ontem"}).status_code == 422
