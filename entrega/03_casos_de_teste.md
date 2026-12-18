# Casos de teste — RotaCerta API v1.3

Todos os resultados esperados abaixo foram calculados exclusivamente a partir da `docs/ESPECIFICACAO.md`. Nos cenários que envolvem data/hora, adota-se como referência padrão o relógio congelado em **`2026-06-15T15:00:00+00:00`** (equivalente a **`2026-06-15 12:00`** em `America/Recife`), exceto quando indicado outro instante.

Massa padrão de viagem válida (`VIAGEM_BASE`) utilizada nas variações:
- `tipo_veiculo`: `"TRUCK"`, `distancia_km`: `100`, `peso_carga_kg`: `8000`, `carga_perigosa`: `false`, `pracas_pedagio`: `2`
- `placa`: `"ABC1234"`, `motorista_nome`: `"Joao Silva"`, `motorista_cpf`: `"529.982.247-25"`, `motorista_mopp`: `false`
- `origem`: `"Recife"`, `destino`: `"Salvador"`, `data_partida`: `"2026-06-20"`

---

## Grupo 1 — Partição de Equivalência

| ID | Regra(s) | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado (teste) |
|---|---|---|---|---|---|
| CT-01 | RF01, RN04, RN06, RN07 | Nenhuma | `POST /api/v1/cotacoes` para cada tipo válido sem carga perigosa:<br>• `VUC`, `100` km, `1000` kg, `0` praças<br>• `TOCO`, `200` km, `3000` kg, `3` praças<br>• `TRUCK`, `100` km, `8000` kg, `2` praças<br>• `CARRETA`, `500` km, `20000` kg, `0` praças<br>• `BITREM`, `500` km, `30000` kg, `0` praças | `200` com valores exatos:<br>• `VUC`: frete `"290.00"`, pedágio `"0.00"`, total `"290.00"`<br>• `TOCO`: frete `"680.00"`, pedágio `"44.40"`, total `"724.40"`<br>• `TRUCK`: frete `"530.00"`, pedágio `"44.40"`, total `"574.40"`<br>• `CARRETA`: frete `"2710.00"`, pedágio `"0.00"`, total `"2710.00"`<br>• `BITREM`: frete `"3440.00"`, pedágio `"0.00"`, total `"3440.00"` | Sim (`tests/test_cotacoes.py::test_cotacao_todos_tipos_veiculo_sem_adicionais`) |
| CT-02 | RF01, RN04, RN07 | Nenhuma | `POST /api/v1/cotacoes`: `BITREM`, `500` km, `30000` kg, `carga_perigosa=false`, `pracas_pedagio=4` | `200`: frete `6,20×500 + 340 = "3440.00"`; pedágio `7,40 × 7 eixos × 4 = "207.20"`; total `"3647.20"`. *(Detecta DEF-04)* | Sim (`tests/test_cotacoes.py::test_cotacao_bitrem_com_pedagio_usa_7_eixos`) |
| CT-03 | RF01 | Repositório limpo | `POST /api/v1/cotacoes` válida seguida de `GET /api/v1/viagens` | Cotação retorna `200` com os 7 campos especificados e `GET /api/v1/viagens` retorna `total_itens = 0` (cotação não cria viagem). | Sim (`tests/test_cotacoes.py::test_cotacao_nao_cria_viagem`) |
| CT-06 | RF01, RN04 | Nenhuma | `POST /api/v1/cotacoes`: `tipo_veiculo` inválido (`"MOTO"`, `"VAN"`, `"vuc"`, `""`) | `422` no formato padrão `{"erros": [...]}` contendo erro no campo `"tipo_veiculo"`. | Sim (`tests/test_cotacoes.py::test_cotacao_tipo_veiculo_inexistente`) |
| CT-07 | RF02, RN01, RN02, RN03 | Repositório limpo; relógio em `2026-06-15T15:00Z` | `POST /api/v1/viagens` com `VIAGEM_BASE`, `motorista_nome="  Joao Silva  "`, `placa=" ABC-1234 "`, `origem=" Recife "`, `destino=" Salvador "` | `201` com `id=1`, `status="AGENDADA"`, `placa="ABC1234"`, `motorista_cpf="52998224725"`, `motorista_nome="Joao Silva"`, `frete_minimo="530.00"`, `pedagio="44.40"`, `valor_total="574.40"` e `criada_em` em ISO 8601. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_valida_retorna_201_e_normaliza_dados`) |
| CT-08 | RF02, RN01 | Repositório limpo | `POST /api/v1/viagens` com placas válidas em maiúsculas: `"ABC1234"`, `"ABC-1234"`, `"  XYZ-9876  "`, `"ABC1D23"` | `201` para todas, armazenadas normalizadas sem espaços/hífen (`"ABC1234"`, `"XYZ9876"`, `"ABC1D23"`). | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_placas_validas_maiusculas_e_hifen`) |
| CT-09 | RF02, RN01 | Repositório limpo | `POST /api/v1/viagens` com placas em minúsculas: `"abc-1234"`, `"abc1d23"`, `"  qwe4r56  "` | `201` com placas convertidas para maiúsculas e sem hífen (`"ABC1234"`, `"ABC1D23"`, `"QWE4R56"`). *(Detecta DEF-06)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_placa_minuscula_e_normalizada`) |
| CT-10 | RF02, RN01 | Repositório limpo | `POST /api/v1/viagens` com placas inválidas: `"AB12345"`, `"ABCD123"`, `"ABC123"`, `"ABC12345"`, `"123ABCD"`, `""` | `422` no formato padrão com erro em `"placa"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_placas_invalidas`) |
| CT-11 | RF02, RN02 | Repositório limpo | `POST /api/v1/viagens` com CPF válido sem pontuação (`"52998224725"`) e com pontuação (`"111.444.777-35"`) | `201` para ambos, armazenando apenas os 11 dígitos (`"52998224725"` e `"11144477735"`). | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_cpf_valido_com_e_sem_pontuacao`) |
| CT-12 | RF02, RN02 | Repositório limpo | `POST /api/v1/viagens` com CPFs válidos cujo 1º ou 2º DV é `0` (resto `10`): `"123.456.789-09"`, `"390.533.447-05"`, `"012.345.678-90"` | `201` para todos, armazenando apenas os 11 dígitos. *(Detecta DEF-08)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_cpf_valido_com_digito_verificador_zero`) |
| CT-13 | RF02, RN02 | Repositório limpo | `POST /api/v1/viagens` com CPFs de 11 dígitos iguais: `"111.111.111-11"`, `"00000000000"`, `"999.999.999-99"` | `422` no formato padrão com erro em `"motorista_cpf"`. *(Detecta DEF-07)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_cpf_digitos_iguais_rejeitado`) |
| CT-14 | RF02, RN02 | Repositório limpo | `POST /api/v1/viagens` com CPFs inválidos (DV errado `"529.982.247-20"`, 10 dígitos `"5299822472"`, 12 dígitos `"529982247250"`, vazio `""`) | `422` no formato padrão com erro em `"motorista_cpf"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_cpf_invalido_dv_ou_tamanho`) |
| CT-22 | RF02, RN03 | Repositório limpo | `POST /api/v1/viagens` com: (a) `origem=""` ou `"   "`; (b) `destino=""` ou `"   "`; (c) `origem="Recife"`, `destino="RECIFE"` (iguais sem distinguir caixa) | `422` no formato padrão indicando `"origem"` em (a) e `"destino"` em (b) e (c). | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_origem_destino_vazios_ou_iguais`) |
| CT-30 | RF02, Seção 5 | Repositório limpo | `POST /api/v1/viagens` omitindo campos obrigatórios (`placa`, `origem`, `data_partida`) ou enviando tipo incompatível (`peso_carga_kg="mil"`) | `422` no formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_campos_obrigatorios_ausentes_retorna_422_padrao`) |
| CT-36 | RF03 | 1 viagem criada (`id=1`) | `GET /api/v1/viagens/1` | `200` com os dados completos da viagem `1`. | Sim (`tests/test_consulta_e_listagem.py::test_consultar_viagem_por_id_existente`) |
| CT-37 | RF03, Seção 2 | Repositório limpo | `GET /api/v1/viagens/999` | `404` com corpo no formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}`. *(Detecta DEF-17)* | Sim (`tests/test_consulta_e_listagem.py::test_consultar_viagem_inexistente_retorna_404_formato_padrao`) |
| CT-38 | RF04 | Repositório limpo | `GET /api/v1/viagens` | `200`: `itens=[]`, `pagina=1`, `tamanho=10`, `total_itens=0`, `total_paginas=0`. | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_vazio`) |
| CT-39 | RF04 | 3 viagens: `id=1` (`2026-06-25`), `id=2` (`2026-06-20`), `id=3` (`2026-06-20`) | `GET /api/v1/viagens` | `200` com itens ordenados por `data_partida` crescente e desempate por `id` crescente: `[2, 3, 1]`. | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_ordenacao_data_partida_e_desempate_id`) |
| CT-40 | RF04 | 2 viagens: uma `AGENDADA` e outra `EM_TRANSITO` | (a) `GET /api/v1/viagens?status=EM_TRANSITO`; (b) `GET /api/v1/viagens?status=INEXISTENTE` | (a) `200` retornando apenas a viagem `EM_TRANSITO`; (b) `422` no formato padrão. | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_filtro_por_status_valido_e_invalido`) |
| CT-41 | RF04, RN01 | Viagem criada com placa `ABC1234` e outra com `XYZ9876` | `GET /api/v1/viagens?placa=ABC-1234` e `GET /api/v1/viagens?placa=abc1234` | `200` retornando 1 item (`placa="ABC1234"`) em ambas as buscas. *(Detecta DEF-14)* | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_filtro_por_placa_normalizada`) |
| CT-49 | RF06 | Nenhuma | `GET /health` | `200` com `status="ok"` e campo `versao` não vazio (`"1.3.0"`). | Sim (`tests/test_health_e_reset.py::test_health_retorna_ok_e_versao`) |
| CT-50 | RF06 | 1 viagem criada (`id=1`) | `POST /api/v1/_teste/reset` seguida de `GET /api/v1/viagens` e nova criação | Reset retorna `204`; listagem retorna `total_itens=0`; nova viagem recebe `id=1`. | Sim (`tests/test_health_e_reset.py::test_reset_apaga_viagens_e_reinicia_sequencia_id`) |

---

## Grupo 2 — Análise de Valor-Limite

| ID | Regra(s) | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado (teste) |
|---|---|---|---|---|---|
| CT-15 | RF01, RN04 | Nenhuma | `POST /api/v1/cotacoes` com `peso_carga_kg` exatamente igual à carga máxima de cada tipo: `VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `CARRETA=33000`, `BITREM=45000` | `200` para todos os 5 tipos (limite superior é inclusivo). *(Detecta DEF-05)* | Sim (`tests/test_cotacoes.py::test_cotacao_peso_no_limite_maximo_e_aceito`) |
| CT-16 | RF01, RN04 | Nenhuma | `POST /api/v1/cotacoes` com `peso_carga_kg`: `-1`, `0` (VUC), `3001` (VUC), `45001` (BITREM) | `422` no formato padrão com erro em `"peso_carga_kg"`. | Sim (`tests/test_cotacoes.py::test_cotacao_peso_invalido_zero_negativo_ou_acima_maximo`) |
| CT-17 | RF02, RN04 | Repositório limpo | `POST /api/v1/viagens` com `VUC` e `peso_carga_kg=3000` (limite exato) e `CARRETA` com `33001` (acima do máximo) | `3000` kg no VUC retorna `201` *(Detecta DEF-05)*; `33001` kg na CARRETA retorna `422` com erro em `"peso_carga_kg"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_peso_no_limite_maximo_e_aceito` e `test_criar_viagem_peso_acima_do_maximo_rejeitado`) |
| CT-18 | RF01, RN05, RN06 | Nenhuma | `POST /api/v1/cotacoes` com `VUC` (`100` kg): `distancia_km=1` (`0` praças) e `distancia_km=3000` (`50` praças) | `200`:<br>• `1` km: frete `"82.10"`, pedágio `"0.00"`, total `"82.10"`<br>• `3000` km (com desconto 10%): `(2,10×3000 + 80)×0,90 = "5742.00"`, pedágio `7,40×2×50 = "740.00"`, total `"6482.00"`. | Sim (`tests/test_cotacoes.py::test_cotacao_distancia_limites_validos`) |
| CT-19 | RF01, RN05 | Nenhuma | `POST /api/v1/cotacoes` com `distancia_km`: `0`, `0.9`, `3000.1`, `10.25` (2 casas decimais) | `422` no formato padrão com erro em `"distancia_km"`. | Sim (`tests/test_cotacoes.py::test_cotacao_distancia_invalida_limites_e_casas_decimais`) |
| CT-20 | RF01 | Nenhuma | `POST /api/v1/cotacoes` com `pracas_pedagio`: `-1` (inválido), `0` (válido), `50` (válido), `51` (inválido) | `0` e `50` retornam `200`; `-1` e `51` retornam `422` com erro em `"pracas_pedagio"`. | Sim (`tests/test_cotacoes.py::test_cotacao_pracas_pedagio_limites_validos_e_invalidos`) |
| CT-21 | RF02, RN03 | Repositório limpo | `POST /api/v1/viagens` com `motorista_nome`: `""`, `"   "`, `"A"` (1 char), `"A"*100`, `"  " + "A"*100 + "  "`, `"A"*101` | `1` char, `100` chars e `100` chars com espaços nas pontas retornam `201`; vazio, só espaços e `101` chars retornam `422` em `"motorista_nome"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_nome_limites_caracteres`) |
| CT-23 | RF02, RN08 | Relógio em `2026-06-15T15:00Z` | `POST /api/v1/viagens` com `data_partida`: `"2026-06-14"` (`hoje - 1`) e `"2026-06-15"` (`hoje`) | `"2026-06-14"` retorna `422` em `"data_partida"`; `"2026-06-15"` retorna `201`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_hoje_e_passado`) |
| CT-24 | RF02, RN08 | Relógio em `2026-06-15T15:00Z` | `POST /api/v1/viagens` com `data_partida="2026-09-13"` (`hoje + 90 dias` exatos) | `201` (limite de 90 dias é inclusivo). *(Detecta DEF-10)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_exatamente_90_dias_e_aceita`) |
| CT-25 | RF02, RN08 | Relógio em `2026-06-15T15:00Z` | `POST /api/v1/viagens` com `data_partida="2026-09-14"` (`hoje + 91 dias`) | `422` no formato padrão com erro em `"data_partida"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_91_dias_rejeitada`) |
| CT-26 | Seção 2, RF02, RN08 | Relógio em `2026-06-16T01:30Z` (`2026-06-15 22:30` em `America/Recife`) | `POST /api/v1/viagens` com `data_partida="2026-06-15"` (ainda é "hoje" em Recife) | `201` (data igual a hoje em `America/Recife`). *(Detecta DEF-09)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_data_partida_respeita_fuso_america_recife`) |
| CT-42 | RF04 | 11 viagens criadas (e teste com 1 viagem criada) | `GET /api/v1/viagens?pagina=1&tamanho=10` (11 viagens) e `GET /api/v1/viagens` (1 viagem) | Para 11 itens (`tamanho=10`): `total_itens=11`, `total_paginas=2`, `len(itens)=10`; na página 2, `len(itens)=1`. Para 1 item: `total_paginas=1`. *(Detecta DEF-15)* | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_paginacao_total_paginas_arredondado_para_cima`) |
| CT-43 | RF04 | 2 viagens criadas | `GET /api/v1/viagens` com `pagina=0`, `tamanho=0`, `tamanho=51` (inválidos) e `pagina=1&tamanho=1`, `pagina=1&tamanho=50` (válidos) | Limites válidos retornam `200`; fora dos limites retornam `422` no formato padrão. | Sim (`tests/test_consulta_e_listagem.py::test_listar_viagens_paginacao_parametros_limites`) |

---

## Grupo 3 — Tabela de Decisão

### 3.1 Cálculo de frete, acréscimo, desconto e arredondamento (RF01, RN04, RN06, RN07)

| ID | Veículo | Distância (km) | Perigosa? | Praças | Regra testada | Resultado esperado (`frete_minimo` / `pedagio` / `valor_total`) | Automatizado (teste) |
|---|---|---|---|---|---|---|---|
| CT-04 | `TRUCK` | `999.9` | `false` | `0` | Limite imediato sem desconto (< 1000) | `3,50×999,9 + 180 = 3679,65` → `"3679.65"` / `"0.00"` / `"3679.65"` | Sim (`tests/test_cotacoes.py::test_cotacao_distancia_999_9_km_nao_recebe_desconto`) |
| CT-05 | `TRUCK` | `1000` | `false` | `0` | Desconto de 10% no limite exato (`>= 1000`) *(Detecta DEF-02)* | `(3,50×1000 + 180) × 0,90 = 3312,00` → `"3312.00"` / `"0.00"` / `"3312.00"` | Sim (`tests/test_cotacoes.py::test_cotacao_distancia_exatamente_1000_km_recebe_desconto`) |
| CT-05B | `CARRETA` | `100` | `true` | `0` | +20% apenas sobre componente de distância (< 1000) *(Detecta DEF-01)* | `4,90×100×1,20 + 260 = 848,00` → `"848.00"` / `"0.00"` / `"848.00"` | Sim (`tests/test_cotacoes.py::test_cotacao_carga_perigosa_incide_apenas_sobre_distancia`) |
| CT-05C | `TRUCK` | `500` | `true` | `4` | +20% sobre distância + pedágio (< 1000) *(Detecta DEF-01)* | `3,50×500×1,20 + 180 = 2280,00`; pedágio `7,40×3×4 = 88,80` → `"2280.00"` / `"88.80"` / `"2368.80"` | Sim (`tests/test_cotacoes.py::test_cotacao_carga_perigosa_incide_apenas_sobre_distancia`) |
| CT-05D | `VUC` | `1000.5` | `true` | `2` | Combinação +20% na distância + 10% desconto + pedágio *(Detecta DEF-01)* | `(2,10×1000,5×1,20 + 80)×0,90 = 2341,134` → `"2341.13"` / `"29.60"` / `"2370.73"` | Sim (`tests/test_cotacoes.py::test_cotacao_carga_perigosa_e_desconto_combinados`) |
| CT-05E | `TRUCK` | `1000.3` | `false` | `0` | Arredondamento `ROUND_HALF_UP` (`.xx5` sobe) *(Detecta DEF-03)* | `(3,50×1000,3 + 180)×0,90 = 3312,945` → `"3312.95"` / `"0.00"` / `"3312.95"` | Sim (`tests/test_cotacoes.py::test_cotacao_arredondamento_meio_para_cima`) |

### 3.2 Carga perigosa × MOPP e Disponibilidade do motorista (RF02, RN10, RN11)

| ID | Regra(s) | Condições (Entrada / Estado) | Resultado esperado (pela especificação) | Automatizado (teste) |
|---|---|---|---|---|
| CT-27 | RF02, RN11 | `carga_perigosa=true`, `motorista_mopp=true` | `201` com `carga_perigosa=true` e `motorista_mopp=true`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_carga_perigosa_com_mopp_true_e_aceita`) |
| CT-28 | RF02, RN11 | `carga_perigosa=true`, `motorista_mopp=false` | `422` no formato padrão com erro em `"motorista_mopp"`. | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_carga_perigosa_com_mopp_false_rejeitada`) |
| CT-29 | RF02, RN11 | `carga_perigosa=true`, campo `motorista_mopp` **omitido** (padrão `false`) | `422` no formato padrão com erro em `"motorista_mopp"`. *(Detecta DEF-11)* | Sim (`tests/test_validacoes_viagem.py::test_criar_viagem_carga_perigosa_sem_campo_mopp_rejeitada`) |
| CT-31 | RF02, RN10 | Mesmo CPF já possui viagem `AGENDADA` em `2026-06-20`; novo agendamento para `2026-06-20` (com e sem pontuação no CPF) | `409` no formato padrão `{"erros": [...]}` indicando conflito do motorista. | Sim (`tests/test_agendamento_conflito.py::test_conflito_motorista_com_viagem_agendada_mesma_data_retorna_409`) |
| CT-32 | RF02, RN10 | Mesmo CPF já possui viagem `EM_TRANSITO` em `2026-06-20`; novo agendamento para `2026-06-20` | `409` no formato padrão (viagem `EM_TRANSITO` é ativa). *(Detecta DEF-13)* | Sim (`tests/test_agendamento_conflito.py::test_conflito_motorista_com_viagem_em_transito_mesma_data_retorna_409`) |
| CT-33 | RF02, RN10 | Mesmo CPF possui viagem `CANCELADA` ou `ENTREGUE` em `2026-06-20`; novo agendamento para `2026-06-20` | `201` em ambos os casos (estados finais não bloqueiam o motorista). | Sim (`tests/test_agendamento_conflito.py::test_motorista_pode_agendar_mesma_data_apos_cancelamento_ou_entrega`) |
| CT-34 | RF02, RN10 | Mesmo CPF possui viagem `AGENDADA` em `2026-06-20`; novo agendamento para `2026-06-21`; e mesma placa em `2026-06-20` com outro CPF | `201` em ambos os casos (datas diferentes para mesmo CPF; CPFs diferentes para mesma placa). | Sim (`tests/test_agendamento_conflito.py::test_motorista_pode_agendar_em_datas_diferentes` e `test_mesma_placa_motoristas_diferentes_mesma_data_permitido`) |
| CT-35 | RF02, RN10, RN11 | Mesmo CPF já tem viagem `AGENDADA` em `2026-06-20` **e** nova requisição tem erro de validação (`carga_perigosa=true` com `motorista_mopp=false`) | `422` (RN10 ocorre somente depois das validações de RN01–RN08 e RN11). | Sim (`tests/test_agendamento_conflito.py::test_precedencia_erro_validacao_422_antes_de_conflito_409`) |

---

## Grupo 4 — Teste de Transição de Estados (`PATCH /api/v1/viagens/{id}/status`)

| ID | Regra(s) | Estado atual (Pré-condição) | Entrada (`status`) | Resultado esperado (pela especificação) | Automatizado (teste) |
|---|---|---|---|---|---|
| CT-44 | RF05, RN09 | `AGENDADA` → `EM_TRANSITO` → `ENTREGUE`; e outra viagem `AGENDADA` → `CANCELADA` | Transições permitidas: `AGENDADA → EM_TRANSITO`, `EM_TRANSITO → ENTREGUE`, `AGENDADA → CANCELADA` | `200` com viagem atualizada refletindo o novo status em cada passo. | Sim (`tests/test_status_viagem.py::test_transicoes_de_status_permitidas`) |
| CT-45 | RF05, RN09 | Viagem em estado `EM_TRANSITO` | `{"status": "CANCELADA"}` | `409` no formato padrão; `GET /api/v1/viagens/{id}` confirma status inalterado (`EM_TRANSITO`). *(Detecta DEF-12)* | Sim (`tests/test_status_viagem.py::test_cancelar_viagem_em_transito_retorna_409`) |
| CT-46 | RF05, RN09 | Todas as demais 12 transições proibidas da matriz 4×4:<br>• De `AGENDADA`: para `AGENDADA`, `ENTREGUE`<br>• De `EM_TRANSITO`: para `AGENDADA`, `EM_TRANSITO`<br>• De `ENTREGUE`: para `AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA`<br>• De `CANCELADA`: para `AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA` | Cada destino proibido | `409` no formato padrão `{"erros": [...]}` e estado preservado sem alteração. | Sim (`tests/test_status_viagem.py::test_transicoes_de_status_proibidas_retornam_409`) |
| CT-47 | RF05, Seção 2 | Viagem existente (`id=1`) | `{"status": "FINALIZADA"}` e `{"status": "em_transito"}` (status inexistentes) | `422` no formato padrão `{"erros": [...]}`. *(Detecta DEF-16)* | Sim (`tests/test_status_viagem.py::test_alterar_status_inexistente_retorna_422`) |
| CT-48 | RF05, Seção 2 | Repositório limpo | `PATCH /api/v1/viagens/999/status` com `{"status": "CANCELADA"}` | `404` no formato padrão `{"erros": [...]}`. *(Detecta DEF-17)* | Sim (`tests/test_status_viagem.py::test_alterar_status_viagem_inexistente_retorna_404_formato_padrao`) |

---

## Matriz de rastreabilidade (Requisitos × Casos de Teste)

| Regra | Descrição resumida | Casos de teste vinculados | Cobertura |
|---|---|---|---|
| **RF01** | Cotar frete (`POST /api/v1/cotacoes`) | CT-01, CT-02, CT-03, CT-04, CT-05, CT-05B, CT-05C, CT-05D, CT-05E, CT-06, CT-15, CT-16, CT-18, CT-19, CT-20 | 100% |
| **RF02** | Agendar viagem (`POST /api/v1/viagens`) | CT-07 a CT-14, CT-17, CT-21 a CT-35 | 100% |
| **RF03** | Consultar viagem (`GET /api/v1/viagens/{id}`) | CT-36, CT-37 | 100% |
| **RF04** | Listar viagens (`GET /api/v1/viagens`) | CT-38, CT-39, CT-40, CT-41, CT-42, CT-43 | 100% |
| **RF05** | Alterar status (`PATCH /api/v1/viagens/{id}/status`) | CT-44, CT-45, CT-46, CT-47, CT-48 | 100% |
| **RF06** | Rotas de apoio (`/health` e `/_teste/reset`) | CT-49, CT-50 | 100% |
| **RN01** | Placa (antiga, Mercosul e normalização) | CT-07, CT-08, CT-09, CT-10, CT-41 | 100% |
| **RN02** | CPF do motorista (DV, repetidos e normalização) | CT-07, CT-11, CT-12, CT-13, CT-14 | 100% |
| **RN03** | Nome, origem e destino | CT-07, CT-21, CT-22 | 100% |
| **RN04** | Tipos de veículo e capacidade | CT-01, CT-02, CT-06, CT-15, CT-16, CT-17 | 100% |
| **RN05** | Distância (1 a 3000 km, até 1 casa decimal) | CT-18, CT-19 | 100% |
| **RN06** | Cálculo de frete mínimo (+20%, -10%, `HALF_UP`) | CT-01, CT-04, CT-05, CT-05B, CT-05C, CT-05D, CT-05E, CT-18 | 100% |
| **RN07** | Pedágio por eixo e valor total | CT-01, CT-02, CT-05C, CT-05D, CT-18 | 100% |
| **RN08** | Data de partida (fuso `America/Recife` e janela de 90 dias) | CT-23, CT-24, CT-25, CT-26 | 100% |
| **RN09** | Ciclo de vida da viagem (matriz 4×4) | CT-44, CT-45, CT-46 | 100% |
| **RN10** | Disponibilidade do motorista e precedência 422 vs 409 | CT-31, CT-32, CT-33, CT-34, CT-35 | 100% |
| **RN11** | Carga perigosa exige curso MOPP | CT-27, CT-28, CT-29, CT-35 | 100% |