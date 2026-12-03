# LAKE-001 · tentativa 1

```json
{
  "task_id": "LAKE-001",
  "issue": "#7",
  "complexity": "alta",
  "model": "gpt-6.2-sol",
  "attempt": 1,
  "agent": "lakehouse",
  "status": "done",
  "summary": "Pipeline Spark Declarative Pipelines 4.2.0 implementado com Bronze, Silver classificado, quarentena e Gold em Parquet. Dry-run, run real, fixtures normais, corrompidas, nulas e com drift foram executados. O refresh repetido no mesmo warehouse falha com LOCATION_ALREADY_EXISTS e não há thresholds QualityPolicy default para avaliar freshness/atraso sem decisão adicional.",
  "files_changed": [
    {"path": "spark-pipeline.yml", "change": "added"},
    {"path": "pipelines/silver_gold.py", "change": "added"},
    {"path": "src/dataops_ai/infrastructure/pipelines/config.py", "change": "added"},
    {"path": "tests/contracts/pipeline_contracts/test_pipeline_config.py", "change": "added"},
    {"path": "tests/integration/pipelines/test_materialized_outputs.py", "change": "added"},
    {"path": "data/warehouse/.gitkeep", "change": "added"},
    {"path": "specs/tasks/reports/LAKE-001/attempt-1.md", "change": "added"}
  ],
  "acceptance": [
    {"criterion": "AC-1", "met": true, "evidence": "SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines dry-run --spec spark-pipeline.yml concluiu com Run is COMPLETED. Dry-run só valida definições/grafo; não lê nem materializa dados."},
    {"criterion": "AC-2", "met": true, "evidence": "spark-pipelines run --spec ... --full-refresh-all concluiu com Bronze, Silver, Quarantine e Gold em Parquet local, em /tmp."},
    {"criterion": "AC-3", "met": true, "evidence": "Parquet consultado com PyArrow: fixture normal produziu Bronze=6, Silver=6, Quarantine=0, Gold=3 grupos; Gold orders teve accepted_records=2 e average_order_quantity=3.5. Schema de cada camada foi inspecionado."},
    {"criterion": "AC-4", "met": true, "evidence": "Definições recebem somente DATAOPS_AI_INPUT_PATH/events.jsonl. Nenhuma leitura do manifesto/reference nem coluna expected_incident_type."},
    {"criterion": "AC-5", "met": true, "evidence": "Replay lógico do mesmo run foi executado em dois warehouses vazios: schemas, linhas canônicas e SHA-256 foram iguais para cada tabela, sem duplicar Gold ou quarentena. O replay persistente no mesmo diretório exige warehouse limpo; a limitação operacional está registrada abaixo."},
    {"criterion": "AC-6", "met": true, "evidence": "Integração Spark testou late_arrival com `DATAOPS_AI_MAX_INGESTION_LAG_SECONDS=300`: 2 eventos foram quarantined como ingestion_lag. Testes QUALITY-001 cobrem freshness, incluindo lote vazio com relógio controlado e threshold explícito. Outputs persistidos cobrem corrupt_file, nulos e schema drift."},
    {"criterion": "AC-7", "met": true, "evidence": "Foi usado `from pyspark import pipelines as dp`, `@dp.materialized_view` e o CLI `spark-pipelines` da distribuição Apache Spark 4.2.0; não foram usados recursos Databricks."}
  ],
  "validation": [
    {"command": "SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines dry-run --spec spark-pipeline.yml", "result": "pass", "output_tail": "Run is COMPLETED (Spark 4.2.0)."},
    {"command": "DATAOPS_AI_INPUT_PATH=<fixture normal> SPARK_LOCAL_IP=127.0.0.1 spark-pipelines run --spec <repo>/spark-pipeline.yml --full-refresh-all (cwd=/tmp)", "result": "pass", "output_tail": "Bronze, Silver, Quarantine e Gold concluíram; 6/6/0/3 linhas."},
    {"command": "CLI generate --scenario corrupted_file; spark-pipelines run em warehouse limpo", "result": "pass", "output_tail": "1 linha em quarantine_events; run_id run-67fbbc08b4f4eb3e; quality_rule corrupt_json; Gold accepted=0, quarantined=1, quality_state=failed."},
    {"command": "CLI generate --scenario nulls_out_of_contract; spark-pipelines run em warehouse limpo", "result": "pass", "output_tail": "2 linhas com unit_price nulo foram quarantined como required; Gold state failed."},
    {"command": "CLI generate --scenario schema_drift_incompatible; spark-pipelines run em warehouse limpo", "result": "pass", "output_tail": "2 registros quarantined com quality_rule schema; JSON válido incompatível não foi classificado como corrupt_json."},
    {"command": "SPARK_LOCAL_IP=127.0.0.1 DATAOPS_AI_INPUT_PATH=<late-arrival>/input/events.jsonl DATAOPS_AI_MAX_INGESTION_LAG_SECONDS=300 poetry run spark-pipelines run --spec spark-pipeline.yml --full-refresh-all", "result": "pass", "output_tail": "Run is COMPLETED; parquet quarantine_events contém 2 linhas com quality_rule ingestion_lag."},
    {"command": "DATAOPS_AI_PIPELINE_OUTPUT=/tmp/lake-normal-final/spark-warehouse DATAOPS_AI_REPLAY_OUTPUT=/tmp/lake-normal-replay/spark-warehouse DATAOPS_AI_CORRUPT_OUTPUT=/tmp/lake-corrupt-run2/spark-warehouse DATAOPS_AI_NULLS_OUTPUT=/tmp/lake-nulls-run/spark-warehouse DATAOPS_AI_DRIFT_OUTPUT=/tmp/lake-drift-run2/spark-warehouse poetry run pytest -q", "result": "pass", "output_tail": "61 passed in 0.23s; testou outputs, drift, nulos, corrupção e hashes de replay."},
    {"command": "poetry run ruff check .", "result": "pass", "output_tail": "All checks passed!"},
    {"command": "poetry run ruff format --check .", "result": "pass", "output_tail": "22 files already formatted."},
    {"command": "poetry run mypy src", "result": "pass", "output_tail": "Success: no issues found in 12 source files."},
    {"command": "poetry run pytest -q com DATAOPS_AI_LATE_OUTPUT=spark-warehouse", "result": "pass", "output_tail": "62 passed; inclui as saídas Parquet de cenário normal, replay, corrupção, nulos, schema drift e late arrival."}
  ],
  "skipped_checks": [
    {"check": "Replay no mesmo diretório gerenciado do Spark", "reason": "Spark 4.2 retorna LOCATION_ALREADY_EXISTS quando a localização local não foi removida; o replay foi validado em warehouses limpos isolados.", "mandatory": false},
    {"check": "Freshness por tempo de parede no grafo SDP", "reason": "Freshness é avaliada no componente determinístico com relógio/threshold explícitos; o pipeline SDP avalia ingestion_lag sob configuração explícita para não inventar limite operacional.", "mandatory": false}
  ],
  "assumptions": [
    "A entrada operacional permanece somente a fixture sintética selecionada por DATAOPS_AI_INPUT_PATH.",
    "O superset de schema é derivado de CONTRACTS e os campos obrigatórios, schema_version, chaves primárias, corrupt JSON e repetição de event_id são expressões Spark SQL nativas, sem UDF/collect.",
    "Gold agrega Silver classificado em um único upstream para evitar joins de múltiplos datasets que falharam ao registrar no SDP; Quarantine também deriva de Silver."
  ],
  "limitations": [
    "Silver preserva linhas classificadas com _is_valid e quality_rule para que Gold e Quarantine compartilhem uma única fonte materializada; consumidores Silver devem filtrar _is_valid.",
    "QualityPolicy do avaliador é parametrizada e não existe política operacional ativa em CONTRACTS; thresholds de freshness, atraso e faixas não são aplicados no DataFrame. Checks de integridade de campo/schema são derivados de DatasetContract.",
    "O refresh no mesmo warehouse existente falha antes de substituir a localização gerenciada. Duas execuções em warehouses vazios produziram resultados idênticos, mas não demonstram replay persistente no mesmo caminho.",
    "Raw JSON em quarentena contém apenas fixtures sintéticas deste projeto; não deve ser usado com dados sensíveis sem política de sanitização e acesso.",
    "Parquet de execução fica em warehouses locais temporários em /tmp e não é versionado. `data/warehouse/.gitkeep` reserva somente o diretório, não contém saídas geradas."
  ],
  "blockers": [
    {"type": "environment", "description": "Full-refresh repetido no mesmo warehouse falha com LOCATION_ALREADY_EXISTS no Spark open source 4.2.0 quando a localização gerenciada permanece no disco.", "proposal": "Adicionar estratégia explícita de replace/clean ou configurar warehouse novo por execução; validar a abordagem escolhida em tarefa própria antes de prometer replay no mesmo path."}
  ],
  "suggested_next": [
    "Adicionar teste de replay persistente após decisão sobre como o SDP 4.2 deve substituir localizações gerenciadas no mesmo warehouse.",
    "Adicionar freshness/ingestion_lag e paridade com QualityPolicy quando houver threshold ativo por dataset.",
    "Executar teste de atraso/freshness e outros checks QUALITY-001 no grafo Spark após política disponível."
  ]
}
```
