"""Testes de disponibilidade do motorista e precedência de validação (RF02, RN10, RN11)."""
import pytest

from tests.conftest import assert_formato_erro


def test_conflito_motorista_com_viagem_agendada_mesma_data_retorna_409(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201

    # Mesmo CPF sem pontuação, outra placa, mesma data_partida
    r2 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "placa": "XYZ9876", "motorista_cpf": "52998224725"},
    )
    assert r2.status_code == 409
    assert_formato_erro(r2, "motorista_cpf")


@pytest.mark.xfail(reason="DEF-13: motorista com viagem EM_TRANSITO na data consegue agendar outra")
def test_conflito_motorista_com_viagem_em_transito_mesma_data_retorna_409(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201
    viagem_id = r1.json()["id"]

    transicao = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "EM_TRANSITO"})
    assert transicao.status_code == 200

    r2 = client.post("/api/v1/viagens", json={**viagem_base, "placa": "XYZ9876"})
    assert r2.status_code == 409
    assert_formato_erro(r2, "motorista_cpf")


@pytest.mark.parametrize("status_final", ["CANCELADA", "ENTREGUE"])
def test_motorista_pode_agendar_mesma_data_apos_cancelamento_ou_entrega(
    client, viagem_base, status_final
):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201
    viagem_id = r1.json()["id"]

    if status_final == "ENTREGUE":
        assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "EM_TRANSITO"}).status_code == 200
    assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": status_final}).status_code == 200

    r2 = client.post("/api/v1/viagens", json={**viagem_base, "placa": "XYZ9876"})
    assert r2.status_code == 201


def test_motorista_pode_agendar_em_datas_diferentes(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201

    r2 = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-06-21"})
    assert r2.status_code == 201


def test_mesma_placa_motoristas_diferentes_mesma_data_permitido(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201

    r2 = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "111.444.777-35"})
    assert r2.status_code == 201


def test_precedencia_erro_validacao_422_antes_de_conflito_409(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201

    # Mesmo CPF na mesma data (RN10), mas também viola RN11 (carga perigosa sem MOPP)
    r2 = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "carga_perigosa": True, "motorista_mopp": False},
    )
    assert r2.status_code == 422
    assert_formato_erro(r2, "motorista_mopp")