"""Testes de máquina de estados e alteração de status (RF05, RN09)."""
import pytest

from tests.conftest import assert_formato_erro


def _criar_no_estado(client, viagem_base, estado_alvo: str) -> int:
    viagem_id = client.post("/api/v1/viagens", json=viagem_base).json()["id"]
    if estado_alvo == "AGENDADA":
        return viagem_id
    if estado_alvo == "CANCELADA":
        assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "CANCELADA"}).status_code == 200
        return viagem_id
    assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "EM_TRANSITO"}).status_code == 200
    if estado_alvo == "ENTREGUE":
        assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "ENTREGUE"}).status_code == 200
    return viagem_id


def test_transicoes_de_status_permitidas(client, viagem_base):
    # Fluxo 1: AGENDADA -> EM_TRANSITO -> ENTREGUE
    v1_id = _criar_no_estado(client, viagem_base, "AGENDADA")
    r1 = client.patch(f"/api/v1/viagens/{v1_id}/status", json={"status": "EM_TRANSITO"})
    assert r1.status_code == 200
    assert r1.json()["status"] == "EM_TRANSITO"

    r2 = client.patch(f"/api/v1/viagens/{v1_id}/status", json={"status": "ENTREGUE"})
    assert r2.status_code == 200
    assert r2.json()["status"] == "ENTREGUE"

    # Fluxo 2: AGENDADA -> CANCELADA
    v2_id = _criar_no_estado(client, {**viagem_base, "data_partida": "2026-06-21"}, "AGENDADA")
    r3 = client.patch(f"/api/v1/viagens/{v2_id}/status", json={"status": "CANCELADA"})
    assert r3.status_code == 200
    assert r3.json()["status"] == "CANCELADA"


@pytest.mark.xfail(reason="DEF-12: sistema permite cancelar viagem que já está EM_TRANSITO")
def test_cancelar_viagem_em_transito_retorna_409(client, viagem_base):
    viagem_id = _criar_no_estado(client, viagem_base, "EM_TRANSITO")
    r = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "CANCELADA"})
    assert r.status_code == 409
    assert_formato_erro(r)
    assert client.get(f"/api/v1/viagens/{viagem_id}").json()["status"] == "EM_TRANSITO"


@pytest.mark.parametrize(
    "origem,destino",
    [
        ("AGENDADA", "AGENDADA"),
        ("AGENDADA", "ENTREGUE"),
        ("EM_TRANSITO", "AGENDADA"),
        ("EM_TRANSITO", "EM_TRANSITO"),
        ("ENTREGUE", "AGENDADA"),
        ("ENTREGUE", "EM_TRANSITO"),
        ("ENTREGUE", "ENTREGUE"),
        ("ENTREGUE", "CANCELADA"),
        ("CANCELADA", "AGENDADA"),
        ("CANCELADA", "EM_TRANSITO"),
        ("CANCELADA", "ENTREGUE"),
        ("CANCELADA", "CANCELADA"),
    ],
)
def test_transicoes_de_status_proibidas_retornam_409(client, viagem_base, origem, destino):
    viagem_id = _criar_no_estado(client, viagem_base, origem)
    r = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": destino})
    assert r.status_code == 409
    assert_formato_erro(r, "status")
    assert client.get(f"/api/v1/viagens/{viagem_id}").json()["status"] == origem


@pytest.mark.xfail(reason="DEF-16: status inexistente causa KeyError/HTTP 500 em vez de 422")
@pytest.mark.parametrize("status_invalido", ["FINALIZADA", "em_transito"])
def test_alterar_status_inexistente_retorna_422(client_sem_raise, viagem_base, status_invalido):
    viagem_id = client_sem_raise.post("/api/v1/viagens", json=viagem_base).json()["id"]
    r = client_sem_raise.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": status_invalido})
    assert r.status_code == 422
    assert_formato_erro(r, "status")


@pytest.mark.xfail(reason="DEF-17: erro 404 retorna {'detail': ...} em vez do formato padrão {'erros': [...]}")
def test_alterar_status_viagem_inexistente_retorna_404_formato_padrao(client):
    r = client.patch("/api/v1/viagens/999/status", json={"status": "CANCELADA"})
    assert r.status_code == 404
    assert_formato_erro(r)