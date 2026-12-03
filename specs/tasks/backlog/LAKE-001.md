# LAKE-001 · Integrar o pipeline Spark Declarative Bronze Silver Gold

| Campo | Valor |
|---|---|
| Agente | lakehouse |
| Issue | #7 |
| Complexidade | alta |
| Fase | integration |
| Etapa final | nenhuma |
| Prioridade | 1 |
| Depende de | QUALITY-001 |
| Paralelo com | nenhum |
| Caminhos próprios | `spark-pipeline.yml`, `pipelines/**`, `src/dataops_ai/infrastructure/pipelines/**`, `tests/integration/pipelines/**`, `tests/contracts/pipeline_contracts/**`, `data/warehouse/.gitkeep` |
| Altera lockfile | não |
| Executa sozinho | sim |

## Objetivo

Integrar contratos e avaliador em um pipeline local Spark Declarative Pipelines (SDP) com camadas Bronze, Silver e Gold em Parquet e replay verificável.

## Contexto

As Issues #3–#5 instalaram PySpark 4.2.0 com suporte SDP, geraram fixtures sintéticas e implementaram avaliação pura. Seguir `specs/foundation/architecture.md`, `specs/architecture/data-platform.md` e as diretrizes de contratos/testes. Fonte oficial: [guia SDP Spark 4.2.0](https://spark.apache.org/docs/4.2.0/declarative-pipelines-programming-guide.html) e [API PySpark Pipelines 4.2.0](https://spark.apache.org/docs/4.2.0/api/python/reference/pyspark.pipelines.html).

## Escopo

- Criar `spark-pipeline.yml` e definições Python pelo SDK open source `from pyspark import pipelines as dp`.
- Bronze lê apenas a fixture observada local, preserva proveniência e `run_id`; Silver aplica contrato/qualidade, dedupe e quarentena explícita; Gold calcula métricas por execução.
- Usar Parquet e diretórios locais configuráveis para warehouse/storage; nenhuma rede/serviço externo.
- Manter definições SDP sem `collect` amplo, writes ocultos ou efeitos colaterais.
- Executar dry-run e run reais; consultar saídas persistidas e registrar schema, contagens e amostras sintéticas.
- Testar replay idempotente, schema drift, nulos, atraso/freshness e quarentena.
- Garantir que o manifesto de referência não entra no pipeline operacional.

Não inclui: Kafka, serviços em nuvem, catálogo gerenciado, recursos Databricks, dashboard ou documentação de usuário.

## Entregáveis

- Spec do pipeline e fontes SDP com Bronze/Silver/Gold.
- Adaptador mínimo de leitura/saída local e quarentena por regra/run.
- Testes de contrato e integração, além de relatório `specs/tasks/reports/LAKE-001/attempt-1.md`.

## Critérios de aceitação

1. `spark-pipelines dry-run` valida o grafo/definições; o relatório deixa claro que dry-run não lê nem grava dados.
2. `spark-pipelines run` consome fixture e materializa Bronze, Silver e Gold em Parquet local.
3. Schemas, contagens, amostras e métricas são consultados após a execução real.
4. Pipeline não consulta manifesto nem persiste rótulos esperados.
5. Dados inválidos são rastreados em quarentena por `run_id` e regra; replay do mesmo run não duplica Gold/quarentena.
6. Testes cobrem contratos das camadas, replay e cenários de drift, nulos, atraso/freshness; pytest, Ruff, formatação e mypy passam.
7. API e comandos usados são comprovadamente da distribuição open source Spark 4.2.0, sem pressupor recursos Databricks.

## Validação

```bash
SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines dry-run --spec spark-pipeline.yml
SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines run --spec spark-pipeline.yml
poetry run pytest
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src
```

Consultar diretórios/tabelas do warehouse em Parquet depois do `run`, e registrar outputs/resumos dos comandos sem vazar conteúdo além das fixtures sintéticas.

## Relatório de conclusão

Registrar cada critério, arquivos, contagens e schemas observados, comandos/resultados, limitações e decisão técnica. Dry-run isolado não satisfaz o critério de materialização real. O agente raiz confere as evidências antes de validar.
