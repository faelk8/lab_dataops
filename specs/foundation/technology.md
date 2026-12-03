# Tecnologias e decisões

## Matriz tecnológica

| Área | Tecnologia e versão | Motivo | Alternativas | Risco |
|---|---|---|---|---|
| Linguagem | Python 3.12 | ambiente disponível e alvo do projeto | Python 3.13+ | confirmar wheels/dependências |
| Processamento | PySpark SDP 4.2.x proposto | local 4.2.0; docs oficiais atuais descrevem API e CLI | PySpark DataFrame + Structured Streaming convencional | `spark-pipelines` falha sem `grpcio-status`; validar extras e Java |
| Banco/incidentes | SQLite + SQLAlchemy 2.x proposto | persistência local simples | JSONL/Parquet | testar replay e sessões |
| Dados | Parquet local + entrada sintética JSON/CSV | offline e acessível por Spark | Delta/Iceberg | não assumir formatos extras sem PoC |
| Testes | pytest, Ruff, mypy | detectados no ambiente | Pyright | registrar versões no setup final |
| Dependências | Poetry 2.3.4 proposto | instalado e reproduzível via lockfile | uv | uv não está instalado |
| Contêineres | Docker + Compose 5.8.1 | daemon disponível | execução local direta | imagem do pipeline não foi validada |
| Interface | Streamlit 1.55.0 instalado | painel local rápido para laboratório | CLI/Prometheus/Grafana | confirmar memória e teste offline |

## Evidência e compatibilidade

Matriz verificada em 2026-12-03. Ambiente: Python 3.12.12, PySpark 4.2.0, OpenJDK 21.0.13, Docker 29.10.1 e Compose 5.8.1. `spark-pipelines --help` executado fora do sandbox falhou por `grpcio-status >= 1.48.1` ausente; não instalar nesta fase. `docker info` retornou versão 29.10.1.

O guia oficial consultado é Spark 4.3.0. Ele documenta `pyspark.pipelines`, CLI `spark-pipelines`, `dry-run` sem leitura/gravação e `run` para execução efetiva. O ambiente local tem PySpark 4.2.0; não assumir que cada detalhe de 4.3 vale para a versão local sem prova.

Fontes primárias:

- [Guia oficial Spark Declarative Pipelines](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html)
- [Guia oficial Structured Streaming](https://spark.apache.org/docs/latest/streaming/index.html)

Não foi consultada nem baixada fonte de benchmark externa; licença e compatibilidade ficam fora do escopo MVP.
