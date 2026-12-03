# DATA-001 · Gerar fixtures sintéticas e contratos de dados

| Campo | Valor |
|---|---|
| Agente | data-engineer |
| Issue | #4 |
| Complexidade | padrao |
| Fase | development |
| Etapa final | nenhuma |
| Prioridade | 1 |
| Depende de | INFRA-001 |
| Paralelo com | nenhum |
| Caminhos próprios | `src/dataops_ai/domain/contracts/**`, `src/dataops_ai/infrastructure/generation/**`, `src/dataops_ai/cli.py`, `scripts/generate_demo_data.py`, `tests/contracts/**`, `tests/unit/generation/**`, `data/fixtures/**` |
| Altera lockfile | não |
| Executa sozinho | sim |

## Objetivo

Criar modelos e contratos versionados, além de um gerador CLI determinístico de dados fictícios para exercícios de qualidade e confiabilidade.

## Contexto

O projeto opera offline e começa com três domínios simples: pedidos, pagamentos fictícios e catálogo de produtos. A verdade de referência do experimento deve ficar separada das entradas que futuramente serão avaliadas por detectores. Seguir `specs/guidelines/data-contracts.md`, `specs/guidelines/data-architecture.md` e o prompt local `05_DATAOPS_AI_PROMPT_CODEX.md`.

## Escopo

- Definir schemas versionados, chaves, timestamps UTC, proveniência e exemplos válidos/inválidos.
- Gerar eventos determinísticos para cenários normal, duplicação, schema drift aditivo/incompatível, nulos, atraso, fonte ausente, variação de volume, outlier e corrupção de arquivo.
- Escrever a entrada do experimento e o manifesto de referência em artefatos separados; manifesto contém `dataset_id`, `run_id`, `event_id`, `event_time`, `ingested_at`, `schema_version`, `expected_incident_type` e `seed`.
- Suportar execução por seed e CLI, mantendo `--version` e `healthcheck`.
- Usar fixtures pequenas e locais, sem download ou dependências externas.

Não inclui: detector de anomalias, camadas SDP, dashboards, banco de incidentes ou documentação de usuário. Kafka e benchmarks remotos ficam fora do MVP desta tarefa.

## Entregáveis

- Contratos de pedidos, pagamentos e produtos.
- Gerador reutilizável e CLI `dataops-ai generate`.
- Fixtures/manifestos pequenos de exemplo e testes contratuais/unitários.
- `specs/tasks/reports/DATA-001/attempt-1.md` com critérios e resultados.

## Critérios de aceitação

1. Mesma seed e parâmetros produzem os mesmos dados e manifesto.
2. Entrada e verdade de referência são arquivos separados; o gerador não injeta o rótulo do manifesto na entrada observada.
3. O manifesto usa UTC e inclui todos os campos definidos no prompt.
4. Cada cenário de falha tem teste que confirma a transformação esperada, sem consultar rótulo na entrada.
5. Execução repetida não duplica nem acumula registros para o mesmo `run_id`.
6. As fixtures são sintéticas, pequenas e suficientes para execução offline.
7. `poetry run pytest`, `poetry run ruff check .`, `poetry run mypy src` e o CLI passam.

## Validação

```bash
poetry run pytest
poetry run ruff check .
poetry run mypy src
poetry run dataops-ai --version
poetry run dataops-ai healthcheck
poetry run dataops-ai generate --help
```

O executor acrescenta comandos específicos para demonstrar repetibilidade por seed, separação dos artefatos e idempotência por `run_id`.

## Relatório de conclusão

Registrar arquivos alterados, cada critério com evidência, comandos e resultados, limitações, decisões e próximos passos. O agente raiz confere as evidências antes de marcar a tarefa validada.
