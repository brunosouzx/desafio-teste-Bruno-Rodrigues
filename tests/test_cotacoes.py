"""Testes de cotação de frete (RF01, RN04, RN05, RN06, RN07)."""
import pytest

from tests.conftest import assert_formato_erro


@pytest.mark.parametrize(
    "tipo_veiculo,distancia_km,peso_carga_kg,pracas_pedagio,frete,pedagio,total",
    [
        ("VUC", 100, 1000, 0, "290.00", "0.00", "290.00"),
        ("TOCO", 200, 3000, 3, "680.00", "44.40", "724.40"),
        ("TRUCK", 100, 8000, 2, "530.00", "44.40", "574.40"),
        ("CARRETA", 500, 20000, 0, "2710.00", "0.00", "2710.00"),
        ("BITREM", 500, 30000, 0, "3440.00", "0.00", "3440.00"),
    ],
)
def test_cotacao_todos_tipos_veiculo_sem_adicionais(
    client, tipo_veiculo, distancia_km, peso_carga_kg, pracas_pedagio, frete, pedagio, total
):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": tipo_veiculo,
            "distancia_km": distancia_km,
            "peso_carga_kg": peso_carga_kg,
            "pracas_pedagio": pracas_pedagio,
        },
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["tipo_veiculo"] == tipo_veiculo
    assert corpo["distancia_km"] == float(distancia_km)
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == pracas_pedagio
    assert corpo["frete_minimo"] == frete
    assert corpo["pedagio"] == pedagio
    assert corpo["valor_total"] == total


@pytest.mark.xfail(reason="DEF-04: pedágio do BITREM cobra 6 eixos em vez de 7")
def test_cotacao_bitrem_com_pedagio_usa_7_eixos(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": "BITREM",
            "distancia_km": 500,
            "peso_carga_kg": 30000,
            "carga_perigosa": False,
            "pracas_pedagio": 4,
        },
    )
    assert r.status_code == 200
    corpo = r.json()
    # RN04/RN07: frete = 6,20*500 + 340 = 3440,00 | pedágio = 7,40*7*4 = 207,20
    assert corpo["frete_minimo"] == "3440.00"
    assert corpo["pedagio"] == "207.20"
    assert corpo["valor_total"] == "3647.20"


def test_cotacao_nao_cria_viagem(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": "VUC", "distancia_km": 50, "peso_carga_kg": 1000},
    )
    assert r.status_code == 200
    assert set(r.json().keys()) == {
        "tipo_veiculo",
        "distancia_km",
        "carga_perigosa",
        "pracas_pedagio",
        "frete_minimo",
        "pedagio",
        "valor_total",
    }
    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0


@pytest.mark.parametrize("tipo_invalido", ["MOTO", "VAN", "vuc", ""])
def test_cotacao_tipo_veiculo_inexistente(client, tipo_invalido):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": tipo_invalido, "distancia_km": 10, "peso_carga_kg": 100},
    )
    assert r.status_code == 422
    assert_formato_erro(r, "tipo_veiculo")


@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422")
@pytest.mark.parametrize(
    "tipo_veiculo,carga_max",
    [
        ("VUC", 3000),
        ("TOCO", 6000),
        ("TRUCK", 14000),
        ("CARRETA", 33000),
        ("BITREM", 45000),
    ],
)
def test_cotacao_peso_no_limite_maximo_e_aceito(client, tipo_veiculo, carga_max):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": tipo_veiculo, "distancia_km": 100, "peso_carga_kg": carga_max},
    )
    assert r.status_code == 200


@pytest.mark.parametrize(
    "tipo_veiculo,peso_invalido",
    [
        ("VUC", -1),
        ("VUC", 0),
        ("VUC", 3001),
        ("BITREM", 45001),
    ],
)
def test_cotacao_peso_invalido_zero_negativo_ou_acima_maximo(client, tipo_veiculo, peso_invalido):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": tipo_veiculo, "distancia_km": 100, "peso_carga_kg": peso_invalido},
    )
    assert r.status_code == 422
    assert_formato_erro(r, "peso_carga_kg")


@pytest.mark.parametrize(
    "distancia_km,pracas_pedagio,frete,pedagio,total",
    [
        (1, 0, "82.10", "0.00", "82.10"),
        (3000, 50, "5742.00", "740.00", "6482.00"),
    ],
)
def test_cotacao_distancia_limites_validos(client, distancia_km, pracas_pedagio, frete, pedagio, total):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": "VUC",
            "distancia_km": distancia_km,
            "peso_carga_kg": 100,
            "pracas_pedagio": pracas_pedagio,
        },
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == frete
    assert corpo["pedagio"] == pedagio
    assert corpo["valor_total"] == total


@pytest.mark.parametrize("distancia_invalida", [0, 0.9, 3000.1, 10.25])
def test_cotacao_distancia_invalida_limites_e_casas_decimais(client, distancia_invalida):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": "VUC", "distancia_km": distancia_invalida, "peso_carga_kg": 100},
    )
    assert r.status_code == 422
    assert_formato_erro(r, "distancia_km")


@pytest.mark.parametrize(
    "pracas,status_esperado",
    [(-1, 422), (0, 200), (50, 200), (51, 422)],
)
def test_cotacao_pracas_pedagio_limites_validos_e_invalidos(client, pracas, status_esperado):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": "VUC",
            "distancia_km": 10,
            "peso_carga_kg": 100,
            "pracas_pedagio": pracas,
        },
    )
    assert r.status_code == status_esperado
    if status_esperado == 422:
        assert_formato_erro(r, "pracas_pedagio")


def test_cotacao_distancia_999_9_km_nao_recebe_desconto(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": "TRUCK", "distancia_km": 999.9, "peso_carga_kg": 5000},
    )
    assert r.status_code == 200
    # RN06: 3,50 * 999,9 + 180 = 3679,65 (sem desconto)
    assert r.json()["frete_minimo"] == "3679.65"
    assert r.json()["valor_total"] == "3679.65"


@pytest.mark.xfail(reason="DEF-02: desconto de 10% não é aplicado exatamente em 1000 km")
def test_cotacao_distancia_exatamente_1000_km_recebe_desconto(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": "TRUCK", "distancia_km": 1000, "peso_carga_kg": 5000},
    )
    assert r.status_code == 200
    # RN06: (3,50 * 1000 + 180) * 0,90 = 3312,00
    assert r.json()["frete_minimo"] == "3312.00"
    assert r.json()["valor_total"] == "3312.00"


@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% incide indevidamente sobre carga_descarga")
@pytest.mark.parametrize(
    "tipo_veiculo,distancia_km,peso_carga_kg,pracas,frete,pedagio,total",
    [
        ("CARRETA", 100, 10000, 0, "848.00", "0.00", "848.00"),
        ("TRUCK", 500, 8000, 4, "2280.00", "88.80", "2368.80"),
    ],
)
def test_cotacao_carga_perigosa_incide_apenas_sobre_distancia(
    client, tipo_veiculo, distancia_km, peso_carga_kg, pracas, frete, pedagio, total
):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": tipo_veiculo,
            "distancia_km": distancia_km,
            "peso_carga_kg": peso_carga_kg,
            "carga_perigosa": True,
            "pracas_pedagio": pracas,
        },
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == frete
    assert corpo["pedagio"] == pedagio
    assert corpo["valor_total"] == total


@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% incide sobre carga_descarga mesmo com desconto de 10%")
def test_cotacao_carga_perigosa_e_desconto_combinados(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={
            "tipo_veiculo": "VUC",
            "distancia_km": 1000.5,
            "peso_carga_kg": 1000,
            "carga_perigosa": True,
            "pracas_pedagio": 2,
        },
    )
    assert r.status_code == 200
    corpo = r.json()
    # RN06: (2,10*1000,5*1,20 + 80) * 0,90 = 2341,134 -> 2341,13 | pedágio: 7,40*2*2 = 29,60
    assert corpo["frete_minimo"] == "2341.13"
    assert corpo["pedagio"] == "29.60"
    assert corpo["valor_total"] == "2370.73"


@pytest.mark.xfail(reason="DEF-03: arredondamento bancário (float/round) diverge de meio para cima")
def test_cotacao_arredondamento_meio_para_cima(client):
    r = client.post(
        "/api/v1/cotacoes",
        json={"tipo_veiculo": "TRUCK", "distancia_km": 1000.3, "peso_carga_kg": 5000},
    )
    assert r.status_code == 200
    # RN06: (3,50 * 1000,3 + 180) * 0,90 = 3312,945 -> ROUND_HALF_UP = 3312,95
    assert r.json()["frete_minimo"] == "3312.95"
    assert r.json()["valor_total"] == "3312.95"