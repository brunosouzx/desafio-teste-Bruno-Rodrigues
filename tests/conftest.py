from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app

DATA_REFERENCIA_UTC = datetime(2026, 6, 15, 15, 0, 0, tzinfo=timezone.utc)
DATA_HOJE_RECIFE = "2026-06-15"


@pytest.fixture(autouse=True)
def congelar_relogio_padrao(monkeypatch):
    """Fixa o relógio em 2026-06-15 12:00 (America/Recife) para determinismo."""
    monkeypatch.setattr(relogio, "agora_utc", lambda: DATA_REFERENCIA_UTC)


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def client_sem_raise():
    """Cliente HTTP que retorna respostas 500 em vez de relançar exceções."""
    repositorio.limpar()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def viagem_base():
    """Payload válido de viagem que não dispara defeitos conhecidos."""
    return {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "carga_perigosa": False,
        "pracas_pedagio": 2,
        "placa": "ABC1234",
        "motorista_nome": "Joao Silva",
        "motorista_cpf": "529.982.247-25",
        "motorista_mopp": False,
        "origem": "Recife",
        "destino": "Salvador",
        "data_partida": "2026-06-20",
    }


def assert_formato_erro(resp, campo_esperado: str | None = None):
    """Valida o formato padrão de erro definido na Seção 2 da especificação."""
    corpo = resp.json()
    assert "erros" in corpo, f"Chave 'erros' ausente na resposta: {corpo}"
    assert isinstance(corpo["erros"], list) and len(corpo["erros"]) > 0
    for item in corpo["erros"]:
        assert isinstance(item.get("campo"), str)
        assert isinstance(item.get("mensagem"), str) and item["mensagem"].strip() != ""
    if campo_esperado is not None:
        campos = [e["campo"] for e in corpo["erros"]]
        assert campo_esperado in campos, f"Campo '{campo_esperado}' não encontrado em {campos}"