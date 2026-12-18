# Suíte de Testes — RotaCerta API (v1.3)

Repositório de avaliação de qualidade e automação de testes da API **RotaCerta v1.3** (`RF01–RF06`, `RN01–RN11`).

## Pré-requisitos

- **Python 3.11 a 3.13** (recomendado **Python 3.12**; versões mais recentes como Python 3.14 não possuem *wheels* pré-compilados para `pydantic-core==2.27.2` no Windows).
- `pip` e `git`.

## Como configurar o ambiente localmente

```bash
# 1. Crie e ative o ambiente virtual (Windows / PowerShell com Python 3.12)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# Linux/macOS:
# python3.12 -m venv .venv && source .venv/bin/activate

# 2. Instale as dependências
pip install -r requirements.txt
```

## Como executar a suíte de testes

A suíte principal executa diretamente em processo via `TestClient` do FastAPI, **sem necessidade de subir servidor**:

```bash
# Execução padrão (configurada via pytest.ini)
pytest

# Execução detalhada
pytest -v

# Execução com relatório de cobertura do pacote app (terminal + HTML em htmlcov/)
pytest -v --cov=app --cov-report=term-missing --cov-report=html
```

### Convenção de `xfail` (`xfail_strict = true`)

Os testes codificam exclusivamente o comportamento esperado pela `docs/ESPECIFICACAO.md`. Casos que falham na versão `1.3.0` por defeitos confirmados estão marcados com `@pytest.mark.xfail(reason="DEF-XX: ...")`. Como o `pytest.ini` define `xfail_strict = true`:

- Na versão atual (`1.3.0`), a suíte conclui verde (`93 passed, 34 xfailed`, sem falhas nem erros, com **99%** de cobertura em `app/`).
- À medida que os defeitos forem corrigidos, os testes correspondentes passarão a acusar `XPASS`, sinalizando que a marcação `xfail` já pode ser removida.

### Execução opcional (exploração manual e revisão T6)

```bash
# Subir a API localmente para testes manuais (Swagger em [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
uvicorn app.main:app --reload

# Executar o arquivo original revisado na tarefa T6 (mantido inalterado)
pytest revisao_ia -v
```

## Integração contínua (CI)

O workflow `.github/workflows/testes.yml` executa automaticamente a suíte com relatório de cobertura a cada `push` e `pull_request`, publicando o resumo no *Job Summary* do GitHub Actions e os relatórios (`htmlcov/`, `coverage.xml` e `relatorio-pytest.xml`) como artefatos.

## Estrutura das entregas (`entrega/`)

- `entrega/01_analise_especificacao.md` — Análise de ambiguidades, lacunas e premissas (T1)
- `entrega/02_plano_de_testes.md` — Estratégia, riscos e plano de testes (T2)
- `entrega/03_casos_de_teste.md` — Casos de teste e matriz de rastreabilidade (T3)
- `entrega/04_defeitos.md` — Relatórios dos 17 defeitos reproduzidos (T5)
- `entrega/05_revisao_testes_ia.md` — Revisão crítica de `revisao_ia/test_gerado_por_ia.py` (T6)
- `entrega/06_relatorio_final.md` — Relatório executivo e recomendação de release (T8)
- `entrega/07_uso_de_ia.md` — Declaração transparente de uso de IA (T8)