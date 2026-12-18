"""Testes de criação e validações de viagem (RF02, RN01, RN02, RN03, RN04, RN08, RN11)."""
from datetime import datetime, timezone

import pytest

from app import relogio
from tests.conftest import assert_formato_erro


def test_criar_viagem_valida_retorna_201_e_normaliza_dados(client, viagem_base):
    payload = {
        **viagem_base,
        "placa": " ABC-1234 ",
        "motorista_nome": "  Joao Silva  ",
        "origem": " Recife ",
        "destino": " Salvador ",
    }
    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["id"] == 1
    assert corpo["status"] == "AGENDADA"
    assert corpo["placa"] == "ABC1234"
    assert corpo["motorista_cpf"] == "52998224725"
    assert corpo["motorista_nome"] == "Joao Silva"
    assert corpo["origem"] == "Recife"
    assert corpo["destino"] == "Salvador"
    assert corpo["frete_minimo"] == "530.00"
    assert corpo["pedagio"] == "44.40"
    assert corpo["valor_total"] == "574.40"
    assert datetime.fromisoformat(corpo["criada_em"])


@pytest.mark.parametrize(
    "placa_entrada,placa_esperada",
    [
        ("ABC1234", "ABC1234"),
        ("ABC-1234", "ABC1234"),
        ("  XYZ-9876  ", "XYZ9876"),
        ("ABC1D23", "ABC1D23"),
    ],
)
def test_criar_viagem_placas_validas_maiusculas_e_hifen(
    client, viagem_base, placa_entrada, placa_esperada
):
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": placa_entrada})
    assert r.status_code == 201
    assert r.json()["placa"] == placa_esperada


@pytest.mark.xfail(reason="DEF-06: placa com letras minúsculas não é convertida para maiúsculas")
@pytest.mark.parametrize(
    "placa_entrada,placa_esperada",
    [
        ("abc-1234", "ABC1234"),
        ("abc1d23", "ABC1D23"),
        ("  qwe4r56  ", "QWE4R56"),
    ],
)
def test_criar_viagem_placa_minuscula_e_normalizada(
    client, viagem_base, placa_entrada, placa_esperada
):
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": placa_entrada})
    assert r.status_code == 201
    assert r.json()["placa"] == placa_esperada


@pytest.mark.parametrize("placa_invalida", ["AB12345", "ABCD123", "ABC123", "ABC12345", "123ABCD", ""])
def test_criar_viagem_placas_invalidas(client, viagem_base, placa_invalida):
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": placa_invalida})
    assert r.status_code == 422
    assert_formato_erro(r, "placa")


@pytest.mark.parametrize(
    "cpf_entrada,cpf_esperado",
    [
        ("52998224725", "52998224725"),
        ("111.444.777-35", "11144477735"),
    ],
)
def test_criar_viagem_cpf_valido_com_e_sem_pontuacao(client, viagem_base, cpf_entrada, cpf_esperado):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": cpf_entrada})
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.xfail(reason="DEF-08: CPF válido com dígito verificador 0 (resto 10) é rejeitado")
@pytest.mark.parametrize(
    "cpf_entrada,cpf_esperado",
    [
        ("123.456.789-09", "12345678909"),
        ("390.533.447-05", "39053344705"),
        ("012.345.678-90", "01234567890"),
    ],
)
def test_criar_viagem_cpf_valido_com_digito_verificador_zero(
    client, viagem_base, cpf_entrada, cpf_esperado
):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": cpf_entrada})
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.xfail(reason="DEF-07: CPF com todos os 11 dígitos iguais é aceito indevidamente")
@pytest.mark.parametrize("cpf_repetido", ["111.111.111-11", "00000000000", "999.999.999-99"])
def test_criar_viagem_cpf_digitos_iguais_rejeitado(client, viagem_base, cpf_repetido):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": cpf_repetido})
    assert r.status_code == 422
    assert_formato_erro(r, "motorista_cpf")


@pytest.mark.parametrize("cpf_invalido", ["529.982.247-20", "5299822472", "529982247250", ""])
def test_criar_viagem_cpf_invalido_dv_ou_tamanho(client, viagem_base, cpf_invalido):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": cpf_invalido})
    assert r.status_code == 422
    assert_formato_erro(r, "motorista_cpf")


@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422")
def test_criar_viagem_peso_no_limite_maximo_e_aceito(client, viagem_base):
    r = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "tipo_veiculo": "VUC", "peso_carga_kg": 3000},
    )
    assert r.status_code == 201
    assert r.json()["peso_carga_kg"] == 3000


def test_criar_viagem_peso_acima_do_maximo_rejeitado(client, viagem_base):
    r = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "tipo_veiculo": "CARRETA", "peso_carga_kg": 33001},
    )
    assert r.status_code == 422
    assert_formato_erro(r, "peso_carga_kg")


@pytest.mark.parametrize(
    "nome,status_esperado",
    [
        ("", 422),
        ("   ", 422),
        ("A", 201),
        ("A" * 100, 201),
        ("  " + "A" * 100 + "  ", 201),
        ("A" * 101, 422),
    ],
)
def test_criar_viagem_nome_limites_caracteres(client, viagem_base, nome, status_esperado):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_nome": nome})
    assert r.status_code == status_esperado
    if status_esperado == 422:
        assert_formato_erro(r, "motorista_nome")


@pytest.mark.parametrize(
    "origem,destino,campo_esperado",
    [
        ("", "Salvador", "origem"),
        ("   ", "Salvador", "origem"),
        ("Recife", "", "destino"),
        ("Recife", "   ", "destino"),
        ("Recife", "RECIFE", "destino"),
    ],
)
def test_criar_viagem_origem_destino_vazios_ou_iguais(
    client, viagem_base, origem, destino, campo_esperado
):
    r = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "origem": origem, "destino": destino},
    )
    assert r.status_code == 422
    assert_formato_erro(r, campo_esperado)


@pytest.mark.parametrize(
    "data_partida,status_esperado",
    [
        ("2026-06-14", 422),  # hoje - 1 dia
        ("2026-06-15", 201),  # hoje
    ],
)
def test_criar_viagem_data_partida_hoje_e_passado(client, viagem_base, data_partida, status_esperado):
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": data_partida})
    assert r.status_code == status_esperado
    if status_esperado == 422:
        assert_formato_erro(r, "data_partida")


@pytest.mark.xfail(reason="DEF-10: agendamento para exatamente hoje + 90 dias é rejeitado")
def test_criar_viagem_data_partida_exatamente_90_dias_e_aceita(client, viagem_base):
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-09-13"})
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-09-13"


def test_criar_viagem_data_partida_91_dias_rejeitada(client, viagem_base):
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-09-14"})
    assert r.status_code == 422
    assert_formato_erro(r, "data_partida")


@pytest.mark.xfail(reason="DEF-09: data 'hoje' é calculada em UTC em vez de America/Recife")
def test_criar_viagem_data_partida_respeita_fuso_america_recife(client, viagem_base, monkeypatch):
    # 2026-06-16 01:30 UTC corresponde a 2026-06-15 22:30 em America/Recife (UTC-3)
    instante_utc = datetime(2026, 6, 16, 1, 30, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(relogio, "agora_utc", lambda: instante_utc)

    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-06-15"})
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-06-15"


def test_criar_viagem_carga_perigosa_com_mopp_true_e_aceita(client, viagem_base):
    r = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "carga_perigosa": True, "motorista_mopp": True},
    )
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["carga_perigosa"] is True
    assert corpo["motorista_mopp"] is True


def test_criar_viagem_carga_perigosa_com_mopp_false_rejeitada(client, viagem_base):
    r = client.post(
        "/api/v1/viagens",
        json={**viagem_base, "carga_perigosa": True, "motorista_mopp": False},
    )
    assert r.status_code == 422
    assert_formato_erro(r, "motorista_mopp")


@pytest.mark.xfail(reason="DEF-11: omitir motorista_mopp com carga_perigosa=true permite criar viagem")
def test_criar_viagem_carga_perigosa_sem_campo_mopp_rejeitada(client, viagem_base):
    payload = {**viagem_base, "carga_perigosa": True}
    payload.pop("motorista_mopp")
    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 422
    assert_formato_erro(r, "motorista_mopp")


def test_criar_viagem_campos_obrigatorios_ausentes_retorna_422_padrao(client, viagem_base):
    payload = {**viagem_base, "peso_carga_kg": "mil"}
    payload.pop("placa")
    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 422
    assert_formato_erro(r, "placa")
    assert_formato_erro(r, "peso_carga_kg")