# Relatório de testes — RotaCerta v1.3

**Para:** Gerente de Produto · **Data:** 18/12/2026 · **Autor:** Bruno Rodrigues de Souza

## Resumo

A versão **1.3** da API RotaCerta **não está pronta para ir a produção**. Foram executados testes exploratórios manuais e uma suíte automatizada de **127 testes** cobrindo 100% dos requisitos funcionais (`RF01–RF06`), 100% das regras de negócio (`RN01–RN11`) e **99% do código** do pacote `app/`. A avaliação revelou **17 defeitos reais e reproduzíveis**, incluindo **3 defeitos críticos** (erro interno HTTP 500, despacho de carga perigosa sem certificação MOPP e rejeição de ~18% dos CPFs válidos no Brasil) e **8 defeitos de severidade alta**, com impacto direto em faturamento, segurança operacional e usabilidade.

## O que foi testado e como

- **Análise de requisitos (T1):** levantamento de 12 pontos de ambiguidade/lacuna na especificação com premissas documentadas para evitar falsos positivos.
- **Testes exploratórios manuais:** executados diretamente na API via Swagger UI antes da inspeção do código, identificando imediatamente erros de fronteira de carga máxima, desconto em 1.000 km, normalização de placas e falha na alteração de status.
- **Testes automatizados (`pytest` + `TestClient`, T3/T4):** 127 execuções (`93 passed`, `34 xfailed` vinculadas aos 17 defeitos) aplicando Partição de Equivalência, Análise de Valor-Limite, Tabela de Decisão e matriz completa de Transição de Estados (16 combinações), com relógio determinístico para validação do fuso `America/Recife` e execução contínua via GitHub Actions.
- **Revisão de testes gerados por IA (T6):** auditoria dos 8 testes em `revisao_ia/test_gerado_por_ia.py`, que passavam mesmo com 17 bugs ativos por apresentarem oráculos invertidos, mocks do próprio código sob teste, falta de isolamento e datas fixas.

## Defeitos encontrados por severidade

| Severidade | Quantidade | IDs | Principais impactos no negócio |
|---|---|---|---|
| **Crítica** | 3 | DEF-08, DEF-11, DEF-16 | Rejeição de CPFs válidos com dígito verificador `0` (~18% dos motoristas); agendamento de carga perigosa sem MOPP quando campo é omitido; erro HTTP 500 em status inexistente. |
| **Alta** | 8 | DEF-01, DEF-04, DEF-05, DEF-07, DEF-09, DEF-12, DEF-13, DEF-15 | Superfaturamento de 20% sobre carga/descarga em cargas perigosas; subfaturamento de pedágio no BITREM (6 vs 7 eixos); bloqueio de carga na capacidade máxima; aceitação de CPFs repetidos (`111.111.111-11`); bloqueio de agendamentos do próprio dia entre 21h e 23h59 (UTC vs Recife); cancelamento indevido de viagem `EM_TRANSITO`; dupla alocação de motorista em trânsito; `total_paginas` truncado ocultando resultados. |
| **Média** | 6 | DEF-02, DEF-03, DEF-06, DEF-10, DEF-14, DEF-17 | Ausência de desconto de 10% exatamente em `1.000` km; arredondamento bancário em vez de *meio para cima*; rejeição de placas em minúsculas na criação e na busca; rejeição de agendamento em exatamente `+90` dias; respostas `404` fora do contrato `{"erros": [...]}`. |
| **Total** | **17** | **DEF-01 a DEF-17** | |

## Cobertura alcançada e o que ficou sem teste

- **Requisitos e regras:** **100%** das rotas (`RF01–RF06`) e regras (`RN01–RN11`) cobertas e rastreadas.
- **Cobertura de código (`pytest-cov`):** **99%** do pacote `app/` (`221` de `222` instruções; 100% em `calculo.py`, `config.py`, `main.py`, `modelos.py`, `regras.py`, `repositorio.py` e `validacoes.py`). A única linha não executada é `app/relogio.py:11` (`datetime.now`), substituída propositalmente por *monkeypatch* para determinismo dos testes.
- **Fora do escopo (sem teste nesta rodada):** testes de carga/estresse/concorrência simultânea, persistência em banco de dados (armazenamento atual é em memória) e testes invasivos de segurança/autenticação (inexistentes na especificação).

## Riscos remanescentes

1. **Rota destrutiva exposta em produção (`POST /api/v1/_teste/reset`):** atualmente registrada sob `/api/v1` sem proteção de ambiente ou autenticação; qualquer chamada apaga integralmente todas as viagens em memória.
2. **Ambiguidades na especificação (T1):** pontos como formato/fuso de `criada_em`, comportamento de `?placa=` inválida, sanitização de caracteres não numéricos em CPF e possibilidade de agendar a mesma placa com dois motoristas no mesmo dia (RN10 restringe apenas o CPF) precisam de alinhamento formal de produto.
3. **Volatilidade dos dados:** por operar em memória, qualquer reinício do servidor descarta todas as viagens agendadas.

## Recomendação sobre a liberação

**Recomendação: NÃO LIBERAR (No-Go) a versão 1.3 para produção.**

Os defeitos encontrados comprometem diretamente o faturamento (DEF-01, DEF-02, DEF-03, DEF-04), a segurança regulatória no transporte de cargas perigosas (DEF-11), a capacidade de cadastrar motoristas válidos (DEF-08) e a estabilidade/integridade operacional da plataforma (DEF-05, DEF-09, DEF-12, DEF-13, DEF-15, DEF-16).

**Condições mínimas para nova rodada de validação e liberação (Go):**
1. Corrigir obrigatoriamente os **3 defeitos Críticos** e os **8 defeitos Altos** (idealmente incluindo também os 6 Médios, dado o baixo esforço de correção).
2. Desabilitar ou restringir a rota `POST /api/v1/_teste/reset` fora de ambientes de teste.
3. Reexecutar a suíte automatizada (`pytest`) confirmando que os testes marcados com `xfail` passem a aprovação normal e que a regressão completa permaneça verde no CI.