# Plano de testes — RotaCerta v1.3

## 1. Objetivo e escopo

Avaliar a qualidade funcional e de contrato da versão **1.3** da API **RotaCerta** antes da liberação para produção, verificando aderência integral à `docs/ESPECIFICACAO.md` (fonte da verdade), automatizando uma suíte de regressão confiável em `pytest`, revisando criticamente testes gerados por IA e fornecendo parecer fundamentado sobre o lançamento.

### 1.1 Dentro do escopo
- **Todos os requisitos funcionais (RF01 a RF06):** cotação de frete (`POST /api/v1/cotacoes`), agendamento de viagem (`POST /api/v1/viagens`), consulta por ID (`GET /api/v1/viagens/{id}`), listagem com filtros, ordenação e paginação (`GET /api/v1/viagens`), alteração de status (`PATCH /api/v1/viagens/{id}/status`) e rotas de apoio (`GET /health`, `POST /api/v1/_teste/reset`).
- **Todas as regras de negócio (RN01 a RN11):** normalização e validação de placa e CPF, validação de campos textuais, limites de peso por tipo de veículo, faixa e precisão de distância, fórmula de frete mínimo (acréscimo de carga perigosa, desconto de longa distância e arredondamento "meio para cima"), pedágio por eixo, janela de data de partida no fuso `America/Recife`, máquina de estados completa, conflito de agenda do motorista e exigência de curso MOPP.
- **Contrato HTTP e tratamento de erros:** códigos `200`, `201`, `204`, `404`, `409` e `422`, tipos/formatos monetários (`"0.00"`) e conformidade com o corpo padrão `{"erros": [{"campo": ..., "mensagem": ...}]}`.
- **Revisão crítica da suíte de IA** (`revisao_ia/test_gerado_por_ia.py`) e **integração contínua** via GitHub Actions com relatório de cobertura do pacote `app`.

### 1.2 Fora do escopo (e por quê)
- **Testes de carga, estresse e concorrência pesada (k6/Locust):** fora do escopo prioritário dentro do orçamento de 10 horas, dado que o risco imediato da v1.3 é corretude funcional e de negócio e o armazenamento atual é apenas em memória.
- **Persistência em banco de dados e recuperação de falhas:** não aplicável, pois a especificação define explicitamente que todos os dados residem em memória.
- **Autenticação, autorização e pentest avançado:** não há requisitos de autenticação/perfis na especificação (embora a exposição da rota `/api/v1/_teste/reset` seja sinalizada como risco operacional no relatório final).
- **Testes de interface gráfica (E2E/UI):** o produto é exclusivamente uma API REST.
- **Correção do código da aplicação:** estritamente fora do escopo (alterar `app/` é proibido pelas regras do desafio).

---

## 2. Análise de riscos

| Risco | Probabilidade | Impacto | Prioridade | Como será tratado |
|---|---|---|---|---|
| **R1 — Erro de cálculo financeiro** (ordem de aplicação do adicional de 20% e desconto de 10%, arredondamento bancário em vez de *meio para cima*, contagem incorreta de eixos no pedágio) | Alta | Crítico (prejuízo financeiro direto ou cobrança indevida em faturamento) | **P0 (Crítica)** | Tabela de decisão completa cobrindo os 5 tipos de veículo, fronteiras `999.9`/`1000` km e casos `.xx5` calculados manualmente em `Decimal` (`ROUND_HALF_UP`). |
| **R2 — Falha de segurança operacional e compliance** (agendamento de carga perigosa sem MOPP, inclusive quando campo é omitido, ou dupla alocação de motorista ativo na mesma data) | Média | Crítico (infração regulatória/segurança viária e quebra de operação) | **P0 (Crítica)** | Testes de tabela de decisão para `carga_perigosa × motorista_mopp` (incluindo omissão do campo) e cenários de conflito RN10 em todos os 4 status + precedência 422 vs 409. |
| **R3 — Quebra de validação de CPF ou erro interno 500** (rejeição de CPFs válidos com dígito verificador 0, aceitação de CPFs repetidos ou crash ao receber status inexistente) | Alta | Crítico (impede cadastro de motoristas reais ou gera indisponibilidade/500) | **P0 (Crítica)** | Partição de equivalência específica para CPFs com resto 10 (DV `0`), dígitos repetidos, DVs inválidos e status inexistentes no `PATCH`. |
| **R4 — Violação da máquina de estados** (cancelar viagem `EM_TRANSITO`, alterar estados finais ou aceitar auto-transições) | Média | Alto (corrupção do ciclo de vida e faturamento/rastreio inconsistente) | **P1 (Alta)** | Matriz completa de transição de estados testando todas as **16 combinações** (4 status de origem × 4 status de destino). |
| **R5 — Erro de fuso horário e janela de data** (uso de UTC em vez de `America/Recife` na virada do dia e erro de fronteira nos 90 dias) | Alta | Alto (bloqueia agendamentos do próprio dia entre 21h e 23h59 ou reduz janela válida) | **P1 (Alta)** | Controle determinístico de `app.relogio.agora_utc()` via `monkeypatch`, simulando `01:30 UTC` (`22:30` do dia anterior em Recife) e fronteiras `-1`, `0`, `+90` e `+91` dias. |
| **R6 — Erros de fronteira em peso, distância e paginação** (`>=` vs `>` na carga máxima, truncamento em `total_paginas`, falha de normalização de placa na criação/filtro) | Alta | Médio/Alto (bloqueia carga cheia, oculta páginas no front-end e quebra buscas) | **P1 (Alta)** | Análise de valor-limite em todos os campos numéricos/textuais e testes multi-página com filtros normalizados. |
| **R7 — Divergência no contrato padrão de erro** (respostas 404/409/422 fora do formato `{"erros": [...]}`) | Média | Médio (quebra tratamento de erros em clientes integrados) | **P2 (Média)** | Função auxiliar de validação de schema de erro aplicada transversalmente em todos os testes negativos. |
| **R8 — Rota `/api/v1/_teste/reset` ativa em produção** | Baixa/Operacional | Crítico (apagamento total dos dados em memória por chamada externa) | **P2 (Monitoramento/Parecer)** | Verificação funcional da rota em ambiente de teste + destaque obrigatório como risco bloqueador no relatório final ao gerente de produto. |

---

## 3. Abordagem

### Níveis e tipos de teste
- **Testes de API / Integração em processo (principal):** execução via `fastapi.testclient.TestClient` sobre a aplicação completa (roteamento, validação Pydantic, regras de negócio, cálculo e repositório em memória), sem necessidade de servidor externo.
- **Testes funcionais (caixa-preta):** derivados diretamente da `docs/ESPECIFICACAO.md`, garantindo que o oráculo de teste reflita os requisitos e não o comportamento atual.
- **Inspeção caixa-branca (auxiliar para diagnóstico):** consulta ao código em `app/` apenas **após** a análise da especificação e exploração inicial, com o objetivo exclusivo de localizar causa raiz (arquivo e linha) para enriquecer os relatórios de defeito e evitar pontos cegos.
- **Testes de contrato e regressão:** validação da estrutura JSON de sucesso e erro em todas as rotas e proteção contínua via GitHub Actions.

### Técnicas de projeto de casos
1. **Partição de Equivalência (PE):** tipos de veículo, formatos de placa e CPF, campos textuais, filtros de listagem e rotas de apoio.
2. **Análise de Valor-Limite (AVL):** fronteiras exatas de peso (`0`, `1`, `carga_max`, `carga_max + 1`), distância (`0.9`, `1`, `999.9`, `1000`, `3000`, `3000.1`), praças de pedágio (`-1`, `0`, `50`, `51`), tamanho do nome (`0`, `1`, `100`, `101`), janela de data (`-1`, `0`, `+90`, `+91` dias) e paginação (`pagina`, `tamanho`).
3. **Tabela de Decisão (TD):** combinações de cálculo financeiro (`carga_perigosa × distancia >= 1000 × pracas_pedagio × tipo_veiculo`) e regras combinadas de agendamento (`carga_perigosa × motorista_mopp` e `RN10 × validações 422`).
4. **Teste de Transição de Estados (TTE):** cobertura exaustiva das 16 transições possíveis do ciclo de vida (`AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA`).

### Testes manuais e exploratórios × automatizados
- **Manual/Exploratório (via Swagger UI `http://127.0.0.1:8000/docs` e `curl`):** realizado logo após a leitura da especificação para validar entendimento do domínio, descobrir defeitos iniciais de forma independente (limites de peso, desconto em 1000 km, placas minúsculas e erro em status) e coletar evidências reproduzíveis para T5.
- **Automatizado (`pytest`):** cobre 100% dos requisitos `RF01–RF06` e `RN01–RN11`, incluindo cenários impossíveis ou difíceis de reproduzir manualmente no horário local (como virada de fuso horário `America/Recife` vs `UTC` e matriz completa de 16 transições). Defeitos confirmados recebem `@pytest.mark.xfail(reason="DEF-XX: ...")` com `xfail_strict = true`.

---

## 4. Ambiente e dados de teste

- **Runtime e ferramentas:** Python 3.12 (evitando incompatibilidade de build de `pydantic-core==2.27.2` no Python 3.14), `pytest==8.3.4`, `pytest-cov==6.0.0`, `fastapi==0.115.6`, `httpx==0.28.1` e `tzdata==2024.2`.
- **Isolamento de estado:** fixture `client` em `tests/conftest.py` executa `repositorio.limpar()` antes e depois de cada teste, garantindo independência total de ordem.
- **Determinismo temporal:** fixture de controle de tempo substitui `app.relogio.agora_utc` via `monkeypatch`, fixando o instante padrão em `2026-06-15T15:00:00+00:00` (`2026-06-15 12:00` em `America/Recife`), sobrescrito pontualmente no teste de virada de fuso (`2026-06-16T01:30:00+00:00` = `2026-06-15 22:30` em Recife).
- **Dados de teste (100% sintéticos):** nomes, placas e CPFs fictícios gerados algoritmicamente (nenhum dado pessoal real). Uso de CPFs válidos segregados em dois grupos: CPFs sem resto 10 (`529.982.247-25`, `111.444.777-35`) como massa base nos demais testes, e CPFs com dígito verificador `0` (`123.456.789-09`, `390.533.447-05`, `012.345.678-90`) exclusivamente para validar a RN02 sem contaminar outros casos.

---

## 5. Critérios de entrada, de saída e de suspensão

- **Critérios de entrada:**
  - Repositório privado criado e primeiro commit realizado com o pacote original intacto.
  - Ambiente virtual configurado com todas as dependências de `requirements.txt` instaladas e os 3 testes de exemplo passando.
  - Leitura integral da `docs/ESPECIFICACAO.md` concluída e ambiguidades registradas (T1).
- **Critérios de saída:**
  - 100% dos requisitos (`RF01–RF06`) e regras de negócio (`RN01–RN11`) rastreados a casos de teste projetados e automatizados.
  - Suíte executando em `pytest` na raiz com **0 falhas e 0 erros** (apenas `passed` e `xfailed` vinculados a defeitos documentados).
  - Todos os defeitos reportados reproduzidos de forma independente, com evidência real e sem falsos positivos.
  - Revisão completa de `revisao_ia/test_gerado_por_ia.py`, pipeline CI verde no GitHub Actions e documentos finais (`T1` a `T8`) revisados.
  - Pastas `app/` e `revisao_ia/` rigorosamente inalteradas.
- **Critérios de suspensão e retomada:**
  - Suspender testes dependentes caso o ambiente local ou o servidor de testes apresente erro de inicialização/dependências; retomar somente após validar `pytest` verde nos testes de fumaça (`GET /health`).
  - Se um defeito bloquear completamente um fluxo maior (ex.: falha na criação de viagens), isolar a massa afetada (ex.: trocar CPF de teste) para continuar validando os demais requisitos sem perder cobertura.

---

## 6. Cronograma (dentro das 10 horas) e métricas de acompanhamento

| Fase | Tempo estimado | Entregável principal |
|---|---|---|
| Preparação do ambiente, Git e testes exploratórios manuais | 1h00 | `.venv` funcional, repo privado, lista inicial de achados |
| T1 — Análise da especificação | 1h00 | `entrega/01_analise_especificacao.md` |
| T2 — Estratégia e plano de testes | 0h45 | `entrega/02_plano_de_testes.md` |
| T3 — Projeto de casos de teste e rastreabilidade | 1h30 | `entrega/03_casos_de_teste.md` |
| T4 — Automação da suíte `pytest` + verificação de cobertura | 2h45 | `tests/` executando verde com `xfail` |
| T5 — Relatórios detalhados de defeitos | 1h15 | `entrega/04_defeitos.md` |
| T6 — Revisão crítica dos testes gerados por IA | 0h45 | `entrega/05_revisao_testes_ia.md` |
| T7 — Pipeline GitHub Actions e `README.md` | 0h30 | `.github/workflows/testes.yml` e `README.md` |
| T8 — Relatório final, declaração de IA e conferência/tag final | 0h30 | `entrega/06_relatorio_final.md`, `entrega/07_uso_de_ia.md`, tag `entrega-final` |
| **Total** | **10h00** | |

### Métricas de acompanhamento
- **Cobertura de requisitos:** % das 17 regras (`RF01–RF06` e `RN01–RN11`) cobertas na matriz de rastreabilidade (meta: **100%**).
- **Cobertura de código:** % de linhas executadas no pacote `app/` medida via `pytest --cov=app --cov-report=term-missing` (meta: **≥ 90%**).
- **Taxa de automação:** proporção de casos projetados em T3 efetivamente automatizados em `tests/`.
- **Perfil de defeitos:** quantidade de defeitos reais encontrados e confirmados por severidade (Crítica, Alta, Média, Baixa) e por módulo/regra.