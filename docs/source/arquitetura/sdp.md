# Spark Declarative Pipelines

O projeto fixa PySpark 4.2.0 com o extra `pipelines`. As definições usam
`from pyspark import pipelines as dp` e `@dp.materialized_view`, porque a fonte
é batch. Não são Databricks Expectations nem dependem de um catálogo cloud.

## Camadas e granularidade

| Dataset materializado | Responsabilidade |
| --- | --- |
| `bronze_events` | JSON bruto, caminho de origem, parsing e metadados |
| `silver_events` | classificação de contrato e duplicidade, preservando todas as linhas |
| `quarantine_events` | linhas inválidas com run/dataset/evento/regra/origem/JSON bruto sintético |
| `gold_quality_metrics` | contagens e média de quantidade por run/dataset |

Silver **não contém apenas aceitos**: consumidores precisam filtrar `_is_valid`.
O ranking usa `run_id`, dataset e `event_id`. Quarentena e Gold derivam da mesma
Silver para evitar joins de múltiplas materializações no grafo local.

Gold armazena aceitos, quarentenados, IDs únicos, duplicatas e média de quantidade
de pedidos aceitos. Todos inválidos geram estado failed; parte inválida degraded;
nenhum inválido healthy nessa classificação limitada. Isso não substitui freshness
ou todas as políticas do avaliador puro.

## Atraso e datas

O limite de atraso no SDP é opcional e explícito:
`DATAOPS_AI_MAX_INGESTION_LAG_SECONDS`, inteiro positivo. Sem configuração, o
pipeline não inventa um limite operacional. O parser utiliza formato ISO UTC
explícito. Freshness de ausência de eventos é responsabilidade da avaliação com
relógio injetado; um dataset sem linhas não produz um grupo Gold artificial.

## Execução e isolamento

Prefira o caminho completo, que gera entrada e warehouse novos:

```bash
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3 --spark
```

Para explorar as definições isoladamente após gerar a fixture padrão:

```bash
poetry run dataops-ai generate --scenario normal --seed 42 --records-per-dataset 2 --output-dir data/fixtures/normal-v1
SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines dry-run --spec spark-pipeline.yml
```

`dry-run` valida grafo/definições; não lê nem materializa dados. O comando real
é `spark-pipelines run --spec spark-pipeline.yml --full-refresh-all`. No catálogo
local, uma segunda execução pode encontrar `LOCATION_ALREADY_EXISTS` no mesmo
warehouse. O helper `run_local_pipeline` cria spec/storage/warehouse isolados em
`sdp-*`, preserva logs e não apaga outputs anteriores. Há timeout de 180 segundos.

A leitura Gold aceita até 5000 grupos e exige exatamente um grupo por run/dataset,
lendo todos os arquivos part-Parquet. Apenas nomes de métricas numéricas finitas
conhecidas podem ser persistidos; campos arbitrários ou segredos são rejeitados.

## Comparação com PySpark imperativo

No SDP, funções retornam DataFrames e o engine organiza o grafo e a materialização.
No equivalente imperativo, o aplicativo teria de ordenar leituras, transformações
e escritas explicitamente. A regra de qualidade ainda seria responsabilidade do
projeto. Esta comparação descreve responsabilidades; não há benchmark de desempenho
ou prova de superioridade de uma abordagem.

Fontes oficiais usadas na implementação: [guia SDP 4.2.0](https://spark.apache.org/docs/4.2.0/declarative-pipelines-programming-guide.html)
e [API pipelines](https://spark.apache.org/docs/4.2.0/api/python/reference/pyspark.pipelines.html).
