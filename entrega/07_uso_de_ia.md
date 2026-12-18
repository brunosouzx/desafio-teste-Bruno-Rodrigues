# Declaração de uso de IA

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| Gemini (Google) | Preparação do ambiente, T1, T2, T3, T4, T5, T6, T7 e T8 | Apoio no diagnóstico do erro de compilação do `pydantic-core` no Python 3.14; estruturação e revisão cruzada da análise de especificação (T1), plano de testes (T2) e casos de teste (T3); auxílio na escrita da suíte `pytest` (T4), consolidação dos relatórios de defeitos (T5), estruturação do code review da T6, configuração do workflow de GitHub Actions (T7) e revisão redacional dos relatórios finais (T8). |

## Principais pedidos (prompts)

1. *"Pode me ajudar a resolver esse desafio? Quero que me fale o que preciso fazer e como fazer."* (planejamento inicial a partir de `INSTRUCOES.md`, `REGRAS.md` e `ESPECIFICACAO.md`, antes de abrir o código de `app/`).
2. *"Primeiro ocorreu erro ao instalar algumas coisas [log do pip install / pydantic-core com Python 3.14]."* (diagnóstico do ambiente local no Windows e migração da `.venv` para Python 3.12).
3. *"Caso eu queira fazer os testes manuais, como eu faço? Gostaria de fazer os testes manuais para que eu aprenda a fazer sem a ajuda de IA."* (roteiro metodológico para conduzir testes exploratórios manuais via Swagger UI antes de automatizar).
4. *"Esses foram os resultados que obtive somente usando a API: [lista de achados manuais em cotação, criação de viagem, listagem e alteração de status]."* (confronto crítico entre meus achados manuais e a especificação para separar defeitos reais de possíveis falsos positivos).
5. *"Pode me ajudar a fazer a montagem para a entrega do teste, seguindo à risca o que está descrito para fazer?"* (geração assistida dos artefatos de T1 a T8 e da suíte `pytest`, validados localmente na sequência).

## O que conferi, corrigi ou descartei

- **Validação manual independente na API (sem IA):** antes de montar a suíte automatizada, subi a API com `uvicorn` e testei manualmente os endpoints pelo Swagger UI, descobrindo por conta própria falhas como a rejeição do peso exatamente no limite máximo (`DEF-05`), a ausência de desconto em exatamente `1000` km (`DEF-02`), a rejeição de placas em minúsculas na criação (`DEF-06`) e na listagem (`DEF-14`), além de falhas ao alterar status com letras minúsculas.
- **Refinamento contra falsos positivos:** no meu teste manual de `PATCH /viagens/{id}/status` com letras minúsculas, suspeitei inicialmente que a API deveria aceitar minúsculas; ao revisar a RF05 e RN09 na especificação, corrigi o diagnóstico: status em minúscula é de fato inválido, mas o defeito real é a API retornar **HTTP 500 (`KeyError`)** em vez de **422** (`DEF-16`). Da mesma forma, investiguei um erro inicial com `distancia_km = 2999.9` e descartei registrá-lo como defeito por não se confirmar isoladamente.
- **Verificação matemática de arredondamento (`DEF-03`):** a primeira sugestão de exemplo da IA (`VUC` com `1000.5` km) acabou retornando `"1962.95"` mesmo no código com `float` devido à representação binária em ponto flutuante; conferimos via script em `Decimal` (`ROUND_HALF_UP`) e substituímos pelo caso `TRUCK` com `1000.3` km, que reproduz de forma determinística a divergência (`"3312.95"` esperado vs `"3312.94"` obtido).
- **Descarte de falso positivo fora da especificação:** ao inspecionar `app/validacoes.py`, verificamos que `normalizar_cpf` remove qualquer caractere não numérico (`\D`), inclusive letras; como a RN02 não explicita a rejeição de caracteres misturados antes da normalização, decidi não abrir defeito em T5 e documentar o ponto como ambiguidade em T1 (`AMB-06`).
- **Execução local e auditoria dos arquivos:** rodei toda a suíte `pytest -v --cov=app --cov-report=term-missing` localmente (`93 passed, 34 xfailed`, 99% de cobertura), conferi o isolamento entre defeitos (evitando misturar `DEF-01`, `DEF-08` ou `DEF-15` em testes de outras regras) e ajustei a nomenclatura dos arquivos de teste para manter rastreabilidade exata com T3 e T5.

## Reflexão: onde a IA ajudou e onde atrapalhou

**Onde ajudou:** acelerou o diagnóstico de ambiente (Python 3.14 vs 3.12), ajudou a estruturar a documentação dentro dos padrões de engenharia de testes (matrizes de risco, rastreabilidade e templates), evitou pontos cegos em defeitos sutis (como fuso horário `America/Recife` vs `UTC`, dígitos verificadores `0` no CPF e omissão de `motorista_mopp`) e agilizou a escrita repetitiva de casos parametrizados em `pytest`.

**Onde exigiu cautela (ou atrapalhou):** sem verificação empírica, uma sugestão teórica pode falhar na prática — como ocorreu inicialmente no caso de arredondamento `VUC 1000.5` — ou gerar testes acoplados a premissas não previstas na especificação. A própria revisão da tarefa T6 (`revisao_ia/test_gerado_por_ia.py`) reforçou na prática que código de teste gerado por IA nunca pode ser aceito sem validação do oráculo contra a especificação, conferência de isolamento e execução real.