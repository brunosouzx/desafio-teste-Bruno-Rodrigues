"""Testes das rotas de apoio (RF06)."""


def test_health_retorna_ok_e_versao(client):
    r = client.get("/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok"
    assert isinstance(corpo.get("versao"), str) and corpo["versao"].startswith("1.3")


def test_reset_apaga_viagens_e_reinicia_sequencia_id(client, viagem_base):
    r1 = client.post("/api/v1/viagens", json=viagem_base)
    assert r1.status_code == 201
    assert r1.json()["id"] == 1

    reset = client.post("/api/v1/_teste/reset")
    assert reset.status_code == 204

    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0

    r2 = client.post("/api/v1/viagens", json=viagem_base)
    assert r2.status_code == 201
    assert r2.json()["id"] == 1