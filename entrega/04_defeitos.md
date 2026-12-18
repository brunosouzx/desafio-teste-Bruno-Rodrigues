# Relatório de Defeitos — RotaCerta API v1.3

Todos os defeitos abaixo foram reproduzidos na versão `1.3.0` da API RotaCerta e verificados frente à `docs/ESPECIFICACAO.md`.

### Resumo por severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| Crítica | 3 | DEF-08, DEF-11, DEF-16 |
| Alta | 8 | DEF-01, DEF-04, DEF-05, DEF-07, DEF-09, DEF-12, DEF-13, DEF-15 |
| Média | 6 | DEF-02, DEF-03, DEF-06, DEF-10, DEF-14, DEF-17 |
| **Total** | **17** | |

---

## DEF-01 — Acréscimo de 20% de carga perigosa incide indevidamente sobre carga e descarga

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_carga_perigosa_incide_apenas_sobre_distancia` |

**Pré-condições**
API em execução (`uvicorn app.main:app`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/cotacoes](http://127.0.0.1:8000/api/v1/cotacoes) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":true,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06, o acréscimo de 20% aplica-se exclusivamente sobre o componente de distância (`4,90 × 100 × 1,20 = 588,00`), somando-se depois a carga e descarga (`260,00`): `frete_minimo = "848.00"`, `pedagio = "0.00"`, `valor_total = "848.00"`.

**Resultado obtido**
HTTP `200` com `frete_minimo = "900.00"` e `valor_total = "900.00"` (R$ 52,00 a mais, correspondente a 20% sobre `260,00`).

**Evidência**
```json
{"tipo_veiculo":"CARRETA","distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":0,"frete_minimo":"900.00","pedagio":"0.00","valor_total":"900.00"}
```

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta porque distorce o valor financeiro em 100% das cotações e viagens com carga perigosa, gerando superfaturamento sistemático (de R$ 16,00 em VUC até R$ 68,00 em BITREM antes de descontos).

**Causa provável**
`app/calculo.py`, linhas 12–14: `carga_descarga` é somada a `componente_km` antes da multiplicação por `1 + ADICIONAL_CARGA_PERIGOSA`.

---

## DEF-02 — Desconto de 10% para longa distância não é aplicado exatamente em 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RF01 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_distancia_exatamente_1000_km_recebe_desconto` |

**Pré-condições**
API em execução (`uvicorn app.main:app`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/cotacoes](http://127.0.0.1:8000/api/v1/cotacoes) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000,"peso_carga_kg":5000,"carga_perigosa":false,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06 ("Viagens a partir de 1.000 km recebem desconto de 10% sobre o frete"): `(3,50 × 1000 + 180,00) × 0,90 = 3680,00 × 0,90 = "3312.00"`.

**Resultado obtido**
HTTP `200` com `frete_minimo = "3680.00"` e `valor_total = "3680.00"` (sem desconto).

**Evidência**
```json
{"tipo_veiculo":"TRUCK","distancia_km":1000.0,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3680.00","pedagio":"0.00","valor_total":"3680.00"}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: erro financeiro relevante (~10% do frete), porém restrito ao valor exato de fronteira `1000` km (distâncias como `1000.1` já recebem o desconto).

**Causa provável**
`app/calculo.py`, linha 15: comparação estrita `if distancia > config.DISTANCIA_DESCONTO_KM:` em vez de `>=`.

---

## DEF-03 — Arredondamento financeiro usa float/round bancário em vez de Decimal "meio para cima"

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RN07 / RF01 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_arredondamento_meio_para_cima` |

**Pré-condições**
API em execução (`uvicorn app.main:app`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/cotacoes](http://127.0.0.1:8000/api/v1/cotacoes) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"peso_carga_kg":5000,"carga_perigosa":false,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06, sem arredondar cálculos intermediários e usando arredondamento "meio para cima" (`0,005 → 0,01`): `(3,50 × 1000,3 + 180,00) × 0,90 = 3681,05 × 0,90 = 3312,945` → `frete_minimo = "3312.95"`, `valor_total = "3312.95"`.

**Resultado obtido**
HTTP `200` com `frete_minimo = "3312.94"` e `valor_total = "3312.94"`.

**Evidência**
```json
{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3312.94","pedagio":"0.00","valor_total":"3312.94"}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: causa divergência de centavos em valores terminados em `.xx5` e introduz imprecisão de ponto flutuante binário em rotina monetária, podendo gerar inconsistência contábil e de conciliação.

**Causa provável**
`app/calculo.py`, linhas 9, 17, 20 e 22: conversão de `Decimal` para `float` e uso de `round()` padrão do Python (*round half to even*) em vez de `Decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.

---

## DEF-04 — Pedágio para veículo BITREM calcula 6 eixos em vez de 7

| Campo | Valor |
|---|---|
| Regra violada | RN04 / RN07 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_bitrem_com_pedagio_usa_7_eixos` |

**Pré-condições**
API em execução (`uvicorn app.main:app`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/cotacoes](http://127.0.0.1:8000/api/v1/cotacoes) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":500,"peso_carga_kg":30000,"carga_perigosa":false,"pracas_pedagio":4}'
```

**Resultado esperado**
Pela tabela de RN04, `BITREM` possui **7 eixos**. Pela RN07: `pedagio = 7,40 × 7 × 4 = "207.20"`, `frete_minimo = "3440.00"`, `valor_total = "3647.20"`.

**Resultado obtido**
HTTP `200` com `pedagio = "177.60"` (equivalente a 6 eixos) e `valor_total = "3617.60"`.

**Evidência**
```json
{"tipo_veiculo":"BITREM","distancia_km":500.0,"carga_perigosa":false,"pracas_pedagio":4,"frete_minimo":"3440.00","pedagio":"177.60","valor_total":"3617.60"}
```

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: provoca prejuízo financeiro direto e recorrente de R$ 7,40 por praça em todas as operações de `BITREM` com pedágio (chegando a R$ 370,00 em viagens com 50 praças).

**Causa provável**
`app/config.py`, linha 13: `EIXOS_PEDAGIO` define `"BITREM": 6`, divergindo de `TIPOS_VEICULO["BITREM"]["eixos"] = 7`.

---

## DEF-05 — Peso exatamente igual à carga máxima do veículo é rejeitado com 422

| Campo | Valor |
|---|---|
| Regra violada | RN04 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_peso_no_limite_maximo_e_aceito` e `tests/test_validacoes_viagem.py::test_criar_viagem_peso_no_limite_maximo_e_aceito` |

**Pré-condições**
API em execução (`uvicorn app.main:app`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/cotacoes](http://127.0.0.1:8000/api/v1/cotacoes) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":3000}'
```
*(Ocorre igualmente em `POST /api/v1/viagens` e para o limite máximo de todos os 5 veículos: 3000, 6000, 14000, 33000 e 45000 kg.)*

**Resultado esperado**
Pela RN04 ("menor ou igual à carga máxima do tipo"), `peso_carga_kg = 3000` para `VUC` deve ser aceito (`200` em cotação; `201` em viagem).

**Resultado obtido**
HTTP `422` rejeitando a carga como acima do máximo.

**Evidência**
```json
{"erros":[{"campo":"peso_carga_kg","mensagem":"Peso acima do máximo de 3000 kg para VUC"}]}
```

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: bloqueia um cenário operacional muito frequente em transportadoras (viagens com lotação máxima exata do veículo), impactando tanto cotações quanto agendamentos.

**Causa provável**
`app/regras.py`, linha 33: `elif tipo is not None and dados.peso_carga_kg >= tipo["carga_max_kg"]:` utiliza `>=` em vez de `>`.

---

## DEF-06 — Placas com letras minúsculas são rejeitadas em vez de normalizadas para maiúsculas

| Campo | Valor |
|---|---|
| Regra violada | RN01 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_placa_minuscula_e_normalizada` |

**Pré-condições**
Repositório limpo (`POST /api/v1/_teste/reset`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"abc-1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
```

**Resultado esperado**
Pela RN01 ("Antes de validar, o sistema remove espaços nas pontas, converte as letras para maiúsculas e remove o hífen"), deve retornar HTTP `201` com `"placa": "ABC1234"`.

**Resultado obtido**
HTTP `422` rejeitando a placa como inválida.

**Evidência**
```json
{"erros":[{"campo":"placa","mensagem":"Placa inválida"}]}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: prejudica a usabilidade e integrações que enviam placas digitadas em minúsculas, embora haja contorno pelo cliente convertendo para maiúsculas antes do envio.

**Causa provável**
`app/validacoes.py`, linhas 8–9: `normalizar_placa` executa `placa.strip().replace("-", "")` sem aplicar `.upper()`.

---

## DEF-07 — CPFs com todos os 11 dígitos iguais são aceitos como válidos

| Campo | Valor |
|---|---|
| Regra violada | RN02 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_cpf_digitos_iguais_rejeitado` |

**Pré-condições**
Repositório limpo (`POST /api/v1/_teste/reset`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"111.111.111-11","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
```

**Resultado esperado**
Pela RN02 ("CPFs com os 11 dígitos iguais, por exemplo `111.111.111-11`, são inválidos"), deve retornar HTTP `422` com erro no campo `"motorista_cpf"`.

**Resultado obtido**
HTTP `201`, criando e persistindo a viagem com `"motorista_cpf": "11111111111"`.

**Evidência**
Resposta HTTP `201` contendo `"motorista_cpf": "11111111111"` e `"status": "AGENDADA"`.

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: compromete a integridade cadastral e fiscal/operacional ao permitir agendamento de cargas com documentos manifestamente inválidos, além de violar requisito explícito da especificação.

**Causa provável**
`app/validacoes.py`, linhas 26–32: `cpf_valido` não verifica `len(set(c)) == 1`, e sequências de dígitos repetidos satisfazem a fórmula módulo 11.

---

## DEF-08 — CPFs válidos com dígito verificador 0 (resto 10) são rejeitados como inválidos

| Campo | Valor |
|---|---|
| Regra violada | RN02 / RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_cpf_valido_com_digito_verificador_zero` |

**Pré-condições**
Repositório limpo (`POST /api/v1/_teste/reset`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"123.456.789-09","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
```

**Resultado esperado**
Pelo algoritmo da Receita Federal (RN02), quando `(soma * 10) % 11` resulta em `10`, o dígito verificador é `0`. Logo, `123.456.789-09` (1º DV = `0`, 2º DV = `9`) é válido e a requisição deve retornar HTTP `201`.

**Resultado obtido**
HTTP `422` rejeitando o CPF como inválido.

**Evidência**
```json
{"erros":[{"campo":"motorista_cpf","mensagem":"CPF inválido"}]}
```

**Justificativa da severidade e da prioridade**
Severidade Crítica e Prioridade Alta: bloqueia sem contorno cerca de 17% a 18% de todos os CPFs reais do Brasil (todo motorista cujo 1º ou 2º cálculo resulte em resto 10), impedindo a operação principal da API.

**Causa provável**
`app/validacoes.py`, linha 23: `_digito` retorna `(soma * 10) % 11` diretamente sem converter resultado `10` para `0` (comparando `c[-2:]` contra string de 3 dígitos como `"105"`).

---

## DEF-09 — Data "hoje" é avaliada em UTC em vez do fuso America/Recife

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 / RN08 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_respeita_fuso_america_recife` |

**Pré-condições**
Relógio da aplicação (`app.relogio.agora_utc`) em `2026-06-16T01:30:00+00:00` (equivalente a `2026-06-15 22:30` em `America/Recife`, UTC-3) — ou execução manual entre 21:00 e 23:59 no horário de Recife.

**Passos para reproduzir**
Via `pytest` (com `monkeypatch` em `app.relogio.agora_utc` para `2026-06-16T01:30:00+00:00`), enviar `POST /api/v1/viagens` com `data_partida = "2026-06-15"`:
```bash
pytest tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_respeita_fuso_america_recife -v
```

**Resultado esperado**
Pela Seção 2 e RN08 ("Hoje é a data corrente em `America/Recife`"), às `22:30` de `2026-06-15` em Recife a data `"2026-06-15"` ainda é hoje e deve retornar HTTP `201`.

**Resultado obtido**
HTTP `422` rejeitando a data como se estivesse no passado.

**Evidência**
```json
{"erros":[{"campo":"data_partida","mensagem":"A data de partida não pode estar no passado"}]}
```

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: durante 3 horas todas as noites (21h00 às 23h59 no horário de Recife), nenhuma transportadora consegue agendar viagens com partida para o próprio dia, além de deslocar o limite de 90 dias em 1 dia nesse intervalo.

**Causa provável**
`app/regras.py`, linha 57: `hoje = relogio.agora_utc().date()` extrai a data diretamente em UTC sem converter para `ZoneInfo(config.FUSO_HORARIO)`.

---

## DEF-10 — Agendamento para exatamente hoje + 90 dias é rejeitado com 422

| Campo | Valor |
|---|---|
| Regra violada | RN08 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_exatamente_90_dias_e_aceita` |

**Pré-condições**
Relógio fixado em `2026-06-15T15:00:00+00:00` (ou uso de `hoje + 90 dias` no dia da execução manual).

**Passos para reproduzir**
Com hoje = `2026-06-15`, enviar `POST /api/v1/viagens` com `data_partida = "2026-09-13"` (`hoje + 90 dias`):
```bash
pytest tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_exatamente_90_dias_e_aceita -v
```

**Resultado esperado**
Pela RN08 ("deve estar a no máximo 90 dias de hoje, inclusive"), deve retornar HTTP `201`.

**Resultado obtido**
HTTP `422` rejeitando a data de partida.

**Evidência**
```json
{"erros":[{"campo":"data_partida","mensagem":"A partida deve ocorrer em até 90 dias"}]}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: viola o limite inclusivo da especificação reduzindo a janela de agendamento de 90 para 89 dias.

**Causa provável**
`app/regras.py`, linha 60: `elif (dados.data_partida - hoje).days >= config.JANELA_AGENDAMENTO_DIAS:` utiliza `>=` em vez de `>`.

---

## DEF-11 — Omitir motorista_mopp com carga_perigosa=true permite agendar viagem sem curso MOPP

| Campo | Valor |
|---|---|
| Regra violada | RF02 / RN11 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_criar_viagem_carga_perigosa_sem_campo_mopp_rejeitada` |

**Pré-condições**
Repositório limpo (`POST /api/v1/_teste/reset`).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"carga_perigosa":true,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
```

**Resultado esperado**
Por RF02, `motorista_mopp` é opcional com padrão `false`. Pela RN11, `carga_perigosa = true` sem `motorista_mopp = true` deve retornar HTTP `422` com erro em `"motorista_mopp"`.

**Resultado obtido**
HTTP `201`, criando a viagem com `"carga_perigosa": true` e `"motorista_mopp": false`.

**Evidência**
Resposta HTTP `201` contendo `"carga_perigosa": true, "motorista_mopp": false, "status": "AGENDADA"`.

**Justificativa da severidade e da prioridade**
Severidade Crítica e Prioridade Alta: falha grave de segurança operacional e compliance legal no transporte de produtos perigosos — qualquer cliente que omita o campo opcional consegue despachar carga perigosa com motorista sem certificação MOPP.

**Causa provável**
`app/modelos.py`, linha 27 (`motorista_mopp: Optional[bool] = None`) combinado com `app/regras.py`, linha 63 (`if dados.carga_perigosa and dados.motorista_mopp is False:`), onde `None is False` avalia como falso e burla a validação, enquanto `app/main.py` linha 66 converte `bool(None)` para `False` ao salvar.

---

## DEF-12 — Sistema permite cancelar viagem que já está EM_TRANSITO

| Campo | Valor |
|---|---|
| Regra violada | RF05 / RN09 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status_viagem.py::test_cancelar_viagem_em_transito_retorna_409` |

**Pré-condições**
Viagem `id=1` criada e atualizada para `EM_TRANSITO`.

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/_teste/reset](http://127.0.0.1:8000/api/v1/_teste/reset)
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
curl -s -X PATCH [http://127.0.0.1:8000/api/v1/viagens/1/status](http://127.0.0.1:8000/api/v1/viagens/1/status) -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
curl -s -X PATCH [http://127.0.0.1:8000/api/v1/viagens/1/status](http://127.0.0.1:8000/api/v1/viagens/1/status) -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado**
Pela RN09 ("Só viagens `AGENDADA` podem ser canceladas"), a última requisição deve retornar HTTP `409` no formato padrão de erro e manter o status `EM_TRANSITO`.

**Resultado obtido**
HTTP `200`, alterando o status da viagem para `"CANCELADA"`.

**Evidência**
Resposta HTTP `200` com `"id": 1, "status": "CANCELADA"`.

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: corrompe a máquina de estados de viagens já em execução na estrada, podendo impactar faturamento, rastreamento e liberação indevida do motorista (RN10).

**Causa provável**
`app/regras.py`, linha 10: `StatusViagem.EM_TRANSITO: {StatusViagem.ENTREGUE, StatusViagem.CANCELADA}` inclui indevidamente `StatusViagem.CANCELADA`.

---

## DEF-13 — Motorista com viagem EM_TRANSITO na mesma data consegue agendar outra viagem

| Campo | Valor |
|---|---|
| Regra violada | RN10 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_agendamento_conflito.py::test_conflito_motorista_com_viagem_em_transito_mesma_data_retorna_409` |

**Pré-condições**
Viagem `id=1` criada para CPF `529.982.247-25` em `2026-12-25` e transicionada para `EM_TRANSITO`.

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/_teste/reset](http://127.0.0.1:8000/api/v1/_teste/reset)
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
curl -s -X PATCH [http://127.0.0.1:8000/api/v1/viagens/1/status](http://127.0.0.1:8000/api/v1/viagens/1/status) -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"XYZ9876","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Maceio","data_partida":"2026-12-25"}'
```

**Resultado esperado**
Pela RN10, viagem ativa engloba `AGENDADA` e `EM_TRANSITO`. A segunda tentativa de agendamento deve retornar HTTP `409` no formato padrão de erro.

**Resultado obtido**
HTTP `201`, criando a viagem `id=2` para o mesmo motorista na mesma data.

**Evidência**
Resposta HTTP `201` com `"id": 2, "motorista_cpf": "52998224725", "data_partida": "2026-12-25", "status": "AGENDADA"`.

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: permite dupla alocação simultânea do mesmo motorista que já se encontra em trânsito, gerando conflito operacional grave.

**Causa provável**
`app/regras.py`, linha 15: `STATUS_ATIVOS = {StatusViagem.AGENDADA}` omite `StatusViagem.EM_TRANSITO`.

---

## DEF-14 — Filtro ?placa= em GET /api/v1/viagens não normaliza hífen nem letras minúsculas

| Campo | Valor |
|---|---|
| Regra violada | RF04 / RN01 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_consulta_e_listagem.py::test_listar_viagens_filtro_por_placa_normalizada` |

**Pré-condições**
Uma viagem criada com `placa = "ABC1234"`.

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/_teste/reset](http://127.0.0.1:8000/api/v1/_teste/reset)
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
curl -s "[http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234](http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234)"
curl -s "[http://127.0.0.1:8000/api/v1/viagens?placa=abc1234](http://127.0.0.1:8000/api/v1/viagens?placa=abc1234)"
```

**Resultado esperado**
Por RF04 ("a placa informada é normalizada como em RN01"), ambas as consultas devem retornar HTTP `200` com `total_itens = 1` contendo a viagem de placa `"ABC1234"`.

**Resultado obtido**
HTTP `200` com `itens = []` e `total_itens = 0` em ambas as consultas.

**Evidência**
```json
{"itens":[],"pagina":1,"tamanho":10,"total_itens":0,"total_paginas":0}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: quebra a busca de viagens por placa para formatos de entrada aceitos pela regra de negócio (com hífen ou minúsculas), mas permite contorno buscando já sem hífen e em maiúsculas.

**Causa provável**
`app/main.py`, linhas 104–105: `if placa: itens = [v for v in itens if v["placa"] == placa]` realiza comparação literal sem normalizar o parâmetro `placa`.

---

## DEF-15 — Campo total_paginas em GET /api/v1/viagens é truncado para baixo

| Campo | Valor |
|---|---|
| Regra violada | RF04 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_consulta_e_listagem.py::test_listar_viagens_paginacao_total_paginas_arredondado_para_cima` |

**Pré-condições**
11 viagens criadas no repositório (ou qualquer quantidade que não seja múltipla exata de `tamanho`, inclusive 1 viagem).

**Passos para reproduzir**
```bash
curl -s -X POST [http://127.0.0.1:8000/api/v1/_teste/reset](http://127.0.0.1:8000/api/v1/_teste/reset)
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
curl -s "[http://127.0.0.1:8000/api/v1/viagens?pagina=1&tamanho=10](http://127.0.0.1:8000/api/v1/viagens?pagina=1&tamanho=10)"
```

**Resultado esperado**
Por RF04 ("número de páginas necessárias para exibir todos os itens filtrados"): para 1 item (`tamanho=10`), `total_paginas = 1`; para 11 itens (`tamanho=10`), `total_paginas = 2` (conforme exemplo da própria spec: 23 itens → 3 páginas).

**Resultado obtido**
Para 1 item (`tamanho=10`), retorna `total_itens = 1` com `total_paginas = 0`. Para 11 itens (`tamanho=10`), retorna `total_paginas = 1`.

**Evidência**
```json
{"itens":[...],"pagina":1,"tamanho":10,"total_itens":1,"total_paginas":0}
```

**Justificativa da severidade e da prioridade**
Severidade Alta e Prioridade Alta: quebra a paginação de qualquer cliente ou interface que consuma a API, fazendo com que a última página (ou até a única página, quando há menos de 10 registros) deixe de ser exibida.

**Causa provável**
`app/main.py`, linha 114: `"total_paginas": total // tamanho` usa divisão inteira (piso) em vez de divisão com teto (`math.ceil(total / tamanho)` ou `(total + tamanho - 1) // tamanho`).

---

## DEF-16 — PATCH /api/v1/viagens/{id}/status com status inexistente retorna HTTP 500 em vez de 422

| Campo | Valor |
|---|---|
| Regra violada | RF05 / Seção 2 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status_viagem.py::test_alterar_status_inexistente_retorna_422` |

**Pré-condições**
Viagem `id=1` criada.

**Passos para reproduzir**
```bash
curl -i -X POST [http://127.0.0.1:8000/api/v1/_teste/reset](http://127.0.0.1:8000/api/v1/_teste/reset)
curl -s -X POST [http://127.0.0.1:8000/api/v1/viagens](http://127.0.0.1:8000/api/v1/viagens) -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"2026-12-25"}'
curl -i -X PATCH [http://127.0.0.1:8000/api/v1/viagens/1/status](http://127.0.0.1:8000/api/v1/viagens/1/status) \
  -H "Content-Type: application/json" -d '{"status":"FINALIZADA"}'
```
*(Também reproduzido com `"status": "em_transito"` em minúsculas.)*

**Resultado esperado**
Por RF05 ("422 quando o status informado não existe") e Seção 2, deve retornar HTTP `422` com corpo `{"erros": [{"campo": "status", "mensagem": "..."}]}`.

**Resultado obtido**
HTTP `500 Internal Server Error` devido a exceção `KeyError: 'FINALIZADA'` não tratada no servidor.

**Evidência**
Status `HTTP/1.1 500 Internal Server Error` com corpo `"Internal Server Error"` e traceback `KeyError: 'FINALIZADA'` em `app/main.py`, linha 122.

**Justificativa da severidade e da prioridade**
Severidade Crítica e Prioridade Alta: uma entrada simples e inválida do cliente provoca erro interno não tratado (HTTP 500) na API, quebrando o contrato de erro, disparando falsos alertas de indisponibilidade em monitoramento e expondo falha de validação de entrada.

**Causa provável**
`app/modelos.py`, linha 35 define `StatusEntrada.status` como `str` (em vez de `StatusViagem`) e `app/main.py`, linha 122 faz lookup direto `StatusViagem[entrada.status]` sem tratamento de `KeyError`.

---

## DEF-17 — Respostas 404 não seguem o formato padrão de erro {"erros": [...]}

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 / RF03 / RF05 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_consulta_e_listagem.py::test_consultar_viagem_inexistente_retorna_404_formato_padrao` e `tests/test_status_viagem.py::test_alterar_status_viagem_inexistente_retorna_404_formato_padrao` |

**Pré-condições**
Repositório limpo (`POST /api/v1/_teste/reset`).

**Passos para reproduzir**
```bash
curl -i [http://127.0.0.1:8000/api/v1/viagens/999](http://127.0.0.1:8000/api/v1/viagens/999)
curl -i -X PATCH [http://127.0.0.1:8000/api/v1/viagens/999/status](http://127.0.0.1:8000/api/v1/viagens/999/status) \
  -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado**
Pela Seção 2 ("Toda resposta 404, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`"), ambas as rotas devem retornar HTTP `404` contendo a chave `"erros"`.

**Resultado obtido**
HTTP `404` com corpo padrão do FastAPI `{"detail": "Viagem não encontrada"}`.

**Evidência**
```json
{"detail":"Viagem não encontrada"}
```

**Justificativa da severidade e da prioridade**
Severidade Média e Prioridade Média: viola explicitamente o contrato global de erros da API e quebra parsers de erro de clientes que esperam sempre a chave `"erros"`, ainda que o código HTTP `404` esteja correto.

**Causa provável**
`app/main.py`, linhas 89 e 121: uso de `raise HTTPException(status_code=404, detail="Viagem não encontrada")` sem `exception_handler` customizado (ou sem retornar `JSONResponse` no formato padrão `{"erros": [...]}`).