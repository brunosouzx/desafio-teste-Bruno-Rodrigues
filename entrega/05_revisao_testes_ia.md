# Revisão de Testes Gerados por IA — `revisao_ia/test_gerado_por_ia.py`

Esta revisão avalia o arquivo `revisao_ia/test_gerado_por_ia.py` sob a ótica de um *pull request* de engenharia de testes. Embora o arquivo passe integralmente ao ser executado com `pytest revisao_ia -v`, ele apresenta falhas severas de **oráculo**, **isolamento**, **determinismo** e **asserções**, mascarando defeitos reais da versão 1.3 e gerando falsa sensação de segurança.

## Problemas estruturais (globais do arquivo)

1. **Ausência de isolamento entre testes:** o objeto `client = TestClient(app)` é instanciado no escopo global do módulo (linhas 16) sem utilizar a fixture `client` de `tests/conftest.py` e sem limpar o repositório em memória (`repositorio.limpar()`) entre os testes. Com isso, o estado criado por um teste vaza para os seguintes.
2. **Não determinismo temporal:** `VIAGEM_BASE["data_partida"]` (linha 27) usa `date.today() + timedelta(days=10)` diretamente do relógio da máquina local, sem controlar `app.relogio.agora_utc()` nem considerar o fuso `America/Recife`.

---

## Revisão teste a teste

### 1. `test_frete_carreta_carga_perigosa` — **Alterar**

- **Problemas identificados:**
  - **Oráculo incorreto (valida o bug do sistema):** espera `frete_minimo == "900.00"`, que corresponde ao cálculo defeituoso atual `(4,90 × 100 + 260,00) × 1,20 = 900,00` (**DEF-01**). Pela RN06, o acréscimo de 20% incide exclusivamente sobre o componente de distância: `4,90 × 100 × 1,20 + 260,00 = 848,00`.
  - **Asserções incompletas:** não verifica `pedagio` nem `valor_total`.
  - **Isolamento:** usa `client` global.
- **Como deveria ficar** *(incorporado em `tests/test_cotacoes.py::test_cotacao_carga_perigosa_incide_apenas_sobre_distancia`)*:
```python
@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% incide indevidamente sobre carga_descarga")
def test_frete_carreta_carga_perigosa(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"