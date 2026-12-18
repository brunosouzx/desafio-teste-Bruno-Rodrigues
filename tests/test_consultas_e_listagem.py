"""Testes de consulta por ID e listagem com filtros, ordenação e paginação (RF03, RF04)."""
from datetime import date, timedelta

import pytest

from tests.conftest import assert_formato_erro


def test_consultar_viagem_por_id_existente(client, viagem_base):
    criada = client.post("/api/v1/viagens", json=viagem_base).json()
    r = client.get(f"/api/v1/viagens/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


@pytest.mark.xfail(reason="DEF-17: erro 404 retorna {'detail': ...} em vez do formato padrão {'erros': [...]}")
def test_consultar_viagem_inexistente_retorna_404_formato_padrao(client):
    r = client.get("/api/v1/viagens/999")
    assert r.status_code == 404
    assert_formato_erro(r)


def test_listar_viagens_vazio(client):
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    assert r.json() == {
        "itens": [],
        "pagina": 1,
        "tamanho": 10,
        "total_itens": 0,
        "total_paginas": 0,
    }


def test_listar_viagens_ordenacao_data_partida_e_desempate_id(client, viagem_base):
    v1 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "data_partida": "2026-06-25", "motorista_cpf": "529.982.247-25"},
    ).json()
    v2 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "data_partida": "2026-06-20", "motorista_cpf": "529.982.247-25"},
    ).json()
    v3 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "data_partida": "2026-06-20", "motorista_cpf": "111.444.777-35"},
    ).json()

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    ids = [item["id"] for item in r.json()["itens"]]
    assert ids == [v2["id"], v3["id"], v1["id"]]


def test_listar_viagens_filtro_por_status_valido_e_invalido(client, viagem_base):
    v1 = client.post("/api/v1/viagens", json=viagem_base).json()
    v2 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "motorista_cpf": "111.444.777-35"},
    ).json()
    client.patch(f"/api/v1/viagens/{v2['id']}/status", json={"status": "EM_TRANSITO"})

    r_ok = client.get("/api/v1/viagens", params={"status": "EM_TRANSITO"})
    assert r_ok.status_code == 200
    corpo = r_ok.json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"][0]["id"] == v2["id"]
    assert corpo["itens"][0]["id"] != v1["id"]

    r_invalido = client.get("/api/v1/viagens", params={"status": "INEXISTENTE"})
    assert r_invalido.status_code == 422
    assert_formato_erro(r_invalido, "status")


@pytest.mark.xfail(reason="DEF-14: filtro ?placa= não normaliza hífen nem letras minúsculas")
@pytest.mark.parametrize("filtro_placa", ["ABC-1234", "abc1234", " abc-1234 "])
def test_listar_viagens_filtro_por_placa_normalizada(client, viagem_base, filtro_placa):
    client.post("/api/v1/viagens", json={**viagem_base, "placa": "ABC1234"})
    client.post(
        "/api/v1/viagens",
        json={**viagem_base, "placa": "XYZ9876", "motorista_cpf": "111.444.777-35"},
    )

    r = client.get("/api/v1/viagens", params={"placa": filtro_placa})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"][0]["placa"] == "ABC1234"


@pytest.mark.xfail(reason="DEF-15: total_paginas usa divisão inteira truncada em vez de teto")
def test_listar_viagens_paginacao_total_paginas_arredondado_para_cima(client, viagem_base):
    base = date(2026, 6, 20)
    for i in range(11):
        resp = client.post(
            "/api/v1/viagens",
            json={**viagem_base, "data_partida": (base + timedelta(days=i)).isoformat()},
        )
        assert resp.status_code == 201

    p1 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 10})
    assert p1.status_code == 200
    assert p1.json()["total_itens"] == 11
    assert len(p1.json()["itens"]) == 10
    assert p1.json()["total_paginas"] == 2

    p2 = client.get("/api/v1/viagens", params={"pagina": 2, "tamanho": 10})
    assert p2.status_code == 200
    assert len(p2.json()["itens"]) == 1
    assert p2.json()["total_paginas"] == 2


@pytest.mark.parametrize(
    "params,status_esperado",
    [
        ({"pagina": 0}, 422),
        ({"tamanho": 0}, 422),
        ({"tamanho": 51}, 422),
        ({"pagina": 1, "tamanho": 1}, 200),
        ({"pagina": 1, "tamanho": 50}, 200),
    ],
)
def test_listar_viagens_paginacao_parametros_limites(client, viagem_base, params, status_esperado):
    client.post("/api/v1/viagens", json=viagem_base)
    client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-06-21"})

    r = client.get("/api/v1/viagens", params=params)
    assert r.status_code == status_esperado
    if status_esperado == 422:
        assert_formato_erro(r)