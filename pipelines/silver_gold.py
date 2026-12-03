"""Contratos, quarentena e métricas do pipeline SDP local."""

from __future__ import annotations

from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import (
    avg,
    coalesce,
    col,
    count,
    countDistinct,
    from_json,
    get_json_object,
    input_file_name,
    lit,
    regexp_extract,
    row_number,
    unix_timestamp,
    when,
)
from pyspark.sql.functions import sum as spark_sum
from pyspark.sql.types import (
    BooleanType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)
from pyspark.sql.window import Window

from dataops_ai.domain.contracts import CONTRACTS
from dataops_ai.infrastructure.pipelines.config import (
    input_fixture_path,
    maximum_ingestion_lag_seconds,
)

spark: SparkSession


def _bronze_source() -> DataFrame:
    """Lê linhas JSON observadas e preserva o caminho de origem.

    Returns:
        DataFrame com conteúdo bruto e proveniência local.
    """
    input_path = input_fixture_path(
        "data/fixtures/normal-v1/run-9f8795d29d3ff11a/input/events.jsonl",
    )
    return (
        spark.read.text(input_path)  # noqa: F821 - namespace injetado pelo SDP.
        .withColumnRenamed("value", "raw_json")
        .withColumn("source_path", input_file_name())
    )


_SPARK_TYPES = {
    "string": StringType,
    "utc_datetime": StringType,
    "decimal_string": StringType,
    "integer": IntegerType,
    "boolean": BooleanType,
}


def _event_schema() -> StructType:
    """Constrói schema Spark superset a partir dos contratos canônicos."""
    fields: dict[str, StructField] = {}
    for contract in CONTRACTS.values():
        for name, type_name in contract.fields.items():
            fields.setdefault(name, StructField(name, _SPARK_TYPES[type_name](), True))
    fields["_corrupt_record"] = StructField("_corrupt_record", StringType(), True)
    return StructType(list(fields.values()))


_EVENT_SCHEMA = _event_schema()


def _parsed_bronze(bronze: DataFrame) -> DataFrame:
    """Expande JSON Bronze em colunas tipadas e registra problemas estruturais."""
    return (
        bronze.withColumn(
            "event",
            from_json(
                col("raw_json"),
                _EVENT_SCHEMA,
                {"mode": "PERMISSIVE", "columnNameOfCorruptRecord": "_corrupt_record"},
            ),
        )
        .select("source_path", "raw_json", "event.*")
        .withColumn(
            "_source_run_id",
            regexp_extract(col("source_path"), r"/(run-[^/]+)/input/", 1),
        )
    )


@dp.materialized_view(name="bronze_events", format="parquet")
def bronze_events() -> DataFrame:
    """Materializa linhas brutas e campos estruturados para consumo das camadas."""
    return _parsed_bronze(_bronze_source())


@dp.materialized_view(name="silver_events", format="parquet")
def silver_events() -> DataFrame:
    """Emite apenas eventos válidos e a primeira ocorrência de cada chave.

    Returns:
        DataFrame Silver deduplicado, com linhagem e run_id efetivo.
    """
    bronze = spark.table("bronze_events")  # noqa: F821 - namespace injetado pelo SDP.
    known_datasets = [dataset.value for dataset in CONTRACTS]
    version = next(iter({contract.schema_version for contract in CONTRACTS.values()}))
    contract_valid = lit(False)
    for dataset, contract in CONTRACTS.items():
        dataset_valid = (col("dataset_id") == dataset.value) & (
            col("schema_version") == contract.schema_version
        )
        for field in contract.fields:
            if field not in contract.nullable_fields:
                dataset_valid = dataset_valid & col(field).isNotNull()
        contract_valid = contract_valid | dataset_valid
    quality_rule = (
        when(
            col("_corrupt_record").isNotNull()
            & get_json_object(col("raw_json"), "$.dataset_id").isNull(),
            lit("corrupt_json"),
        )
        .when(col("dataset_id").isNull() | ~col("dataset_id").isin(known_datasets), lit("dataset"))
        .when(col("schema_version").isNull() | (col("schema_version") != version), lit("schema"))
        .when(col("_corrupt_record").isNotNull(), lit("schema"))
        .when(~contract_valid, lit("required"))
    )
    maximum_lag = maximum_ingestion_lag_seconds()
    if maximum_lag is not None:
        iso_utc_format = "yyyy-MM-dd'T'HH:mm:ssX"
        ingestion_lag = unix_timestamp("ingested_at", iso_utc_format) - unix_timestamp(
            "event_time", iso_utc_format
        )
        quality_rule = quality_rule.when(ingestion_lag > lit(maximum_lag), lit("ingestion_lag"))
    normalized = bronze.withColumn(
        "run_id", coalesce(col("run_id"), col("_source_run_id"), lit("run-unknown"))
    )
    ranked = normalized.withColumn("quality_rule", quality_rule).withColumn(
        "_duplicate_rank",
        row_number().over(
            Window.partitionBy("run_id", "dataset_id", "event_id").orderBy("source_path")
        ),
    )
    return ranked.withColumn(
        "quality_rule",
        when(col("quality_rule").isNotNull(), col("quality_rule")).when(
            col("_duplicate_rank") > 1, lit("duplicate_event_id")
        ),
    ).withColumn("_is_valid", col("quality_rule").isNull())


@dp.materialized_view(name="quarantine_events", format="parquet")
def quarantine_events() -> DataFrame:
    """Registra erros de parsing, contrato e duplicidade com sua regra.

    Returns:
        DataFrame de quarentena sem consulta ao manifesto de referência.
    """
    return (
        spark.table("silver_events")  # noqa: F821 - namespace injetado pelo SDP.
        .where(~col("_is_valid"))
        .select("run_id", "dataset_id", "event_id", "quality_rule", "source_path", "raw_json")
    )  # noqa: F821 - namespace injetado pelo SDP.


@dp.materialized_view(name="gold_quality_metrics", format="parquet")
def gold_quality_metrics() -> DataFrame:
    """Reconcilia entradas, aceitos e quarentena por dataset e run_id.

    Returns:
        Métricas Gold por execução sem rótulos esperados.
    """
    classified = spark.table("silver_events")  # noqa: F821 - namespace injetado pelo SDP.
    return (
        classified.groupBy("run_id", "dataset_id")
        .agg(
            count(when(col("_is_valid"), 1)).alias("accepted_records"),
            count(when(~col("_is_valid"), 1)).alias("quarantined_records"),
            countDistinct(when(col("_is_valid"), col("event_id"))).alias("unique_event_ids"),
            spark_sum(when(col("quality_rule") == "duplicate_event_id", 1).otherwise(0)).alias(
                "duplicate_records"
            ),
            avg(when(col("_is_valid"), col("quantity"))).alias("average_order_quantity"),
        )
        .withColumn(
            "quality_state",
            when((col("accepted_records") == 0) & (col("quarantined_records") > 0), lit("failed"))
            .when(col("quarantined_records") > 0, lit("degraded"))
            .otherwise(lit("healthy")),
        )
    )
