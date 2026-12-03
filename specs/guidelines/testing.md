# Diretrizes de testes

Implementação não fica pronta sem critérios e evidências nos relatórios. Os comandos abaixo são planejados; tornam-se oficiais depois de configurados e executados.

## Comandos

| Escopo | Comando planejado | Observações |
|---|---|---|
| Workspace | `poetry run mypy src` | tipagem estática |
| Workspace | `poetry run ruff check .` | lint sem correção automática |
| Workspace | `poetry run ruff format --check .` | formatação |
| Workspace | `poetry run pytest` | unitários/contratos/integração |
| Contêiner | `docker compose build` + smoke | exige Docker daemon e imagem definida |
| Arquitetura | `poetry run lint-imports` | validar limites entre camadas |
| SDP | `spark-pipelines dry-run` e `spark-pipelines run` | o primeiro não comprova leitura/escrita |
| Persistência | testes SQLAlchemy/SQLite para rollback e fechamento | sem conexão a banco compartilhado |

## Execução paralela

O fluxo de Issues atual é sequencial, não há onda paralela prevista. Caso o escopo mude, testes devem usar diretórios/DB/portas derivados do ID da tarefa e nunca apontar para estado persistente compartilhado.

## O que testar

Regras unitárias, schemas e dados inválidos, separação de labels, integração Spark/SQLite/Parquet, reprocessamento, idempotência, freshness com relógio simulado UTC, observabilidade e E2E offline. Testes devem cobrir ausência de dados, drift, nulos, duplicatas, atraso, variação de volume e corrupção. Não declarar métrica antes de executar o cenário.
