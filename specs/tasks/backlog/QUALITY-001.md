# QUALITY-001 · Avaliar qualidade dos dados com regras determinísticas

| Campo | Valor |
|---|---|
| Agente | data-quality |
| Issue | #5 |
| Complexidade | padrao |
| Fase | development |
| Etapa final | nenhuma |
| Prioridade | 1 |
| Depende de | DATA-001 |
| Paralelo com | nenhum |
| Caminhos próprios | `src/dataops_ai/domain/quality/**`, `src/dataops_ai/application/quality/**`, `src/dataops_ai/cli.py`, `tests/unit/quality/**`, `tests/contracts/test_quality_policies.py` |
| Altera lockfile | não |
| Executa sozinho | sim |

## Objetivo

Avaliar qualidade e confiabilidade por dataset e execução usando políticas explícitas e contratos comuns, produzindo estado e evidências determinísticas sem consumir os rótulos de referência.

## Contexto

`DATA-001` fornece contratos para pedidos, pagamentos e produtos e cenários sintéticos com input e manifesto em caminhos separados. Seguir `specs/guidelines/data-contracts.md`, `specs/guidelines/testing.md` e `specs/foundation/requirements.md`. A ausência de dado suficiente deve resultar em `unknown`, nunca em sucesso presumido.

## Escopo

- Implementar políticas por dataset com limites configuráveis de volume, freshness, nulidade, unicidade e faixa/consistência.
- Aplicar contratos existentes e calcular métricas por `run_id` sem acumular resultados entre replays.
- Classificar o pipeline como `healthy`, `degraded`, `failed` ou `unknown`; distinguir dados inválidos de falha técnica do avaliador.
- Gerar violações com regra, severidade, ação, observado/esperado e evidência sem payload sensível.
- Aceitar relógio de referência UTC como entrada explícita e avaliar ausência de eventos/freshness.
- Manter avaliação pura e independente de Spark, banco, rede, LLM e manifesto de referência.

Não inclui: persistência, quarentena física, dashboard, métricas históricas ou pipelines SDP, que serão implementados em Issues posteriores.

## Entregáveis

- Política tipada configurável e validador de limites.
- Avaliador de qualidade e estados com resultados estáveis por execução.
- Testes para dados válidos/inválidos, relógio/ausência, replay, métricas e cenários.
- `specs/tasks/reports/QUALITY-001/attempt-1.md` com comandos, reconciliação e limitações.

## Critérios de aceitação

1. Mesmos eventos, política e instante de avaliação produzem o mesmo resultado para `run_id`.
2. Dados insuficientes resultam em `unknown`; ausência de eventos quando a janela prevê dados sinaliza freshness e não `healthy`.
3. Limiares são explícitos por dataset, validados e não codificados como universais.
4. Violações contêm regra, severidade, ação, observado/esperado e evidência objetiva.
5. Avaliador técnico com falha não se mascara como violação de dados; suspeitas não são apresentadas como RCA comprovada.
6. Testes cobrem completude, tipos/schema, unicidade, consistência, volume, freshness/UTC, duplicatas, atraso, drift, nulos, outlier, ausência e reprocessamento, sem ler o manifesto.
7. `poetry run pytest`, Ruff, formatação e mypy passam; reconciliação confirma entradas/duplicatas/rejeições por `run_id`.

## Validação

```bash
poetry run pytest
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src
poetry run dataops-ai --version
```

Acrescente comandos específicos para cada regra, estado e reexecução idempotente; registre saídas e resultados.

## Relatório de conclusão

O executor registra arquivos, cada critério com evidência, comandos e resultados, limitações e propostas. O agente raiz confere a suíte e o relatório antes de marcar a tarefa validada.
