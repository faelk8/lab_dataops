# VAL-001 · tentativa 1

```json
{
  "task_id": "VAL-001",
  "issue": "#9",
  "complexity": "alta",
  "model": "gpt-6.1-sol",
  "attempt": 1,
  "agent": "data-engineer",
  "status": "done",
  "summary": "CLI experiment offline com 33 decisões binárias, políticas explícitas, ledger incremental SHA-256 por destino/contexto, replay/retomada e importação de Gold real Spark SDP no SQLite.",
  "files_changed": [
    {
      "path": "src/dataops_ai/application/experiments/runner.py",
      "change": "added"
    },
    {
      "path": "src/dataops_ai/infrastructure/ingestion/batch.py",
      "change": "added"
    },
    {
      "path": "src/dataops_ai/infrastructure/pipelines/gold.py",
      "change": "added"
    },
    {
      "path": "src/dataops_ai/infrastructure/pipelines/local_run.py",
      "change": "added"
    },
    {
      "path": "src/dataops_ai/cli.py",
      "change": "modified"
    },
    {
      "path": "tests/integration/experiments/test_experiment.py",
      "change": "added"
    },
    {
      "path": "tests/unit/experiments/test_gold.py",
      "change": "added"
    },
    {
      "path": "tests/unit/experiments/test_observed.py",
      "change": "added"
    },
    {
      "path": "data/experiments/seed-42-results.json",
      "change": "added"
    },
    {
      "path": "Dockerfile",
      "change": "modified"
    },
    {
      "path": "compose.yaml",
      "change": "modified"
    }
  ],
  "acceptance": [
    {
      "criterion": "AC-1",
      "met": true,
      "evidence": "Experimento executou 11 cenários x 3 datasets com seed 42, 4 registros por domínio e relógio 2025-01-01T01:00Z. Políticas sintéticas declaradas em experiment_policy, sem limiar universal."
    },
    {
      "criterion": "AC-2",
      "met": true,
      "evidence": "Matriz binária por cenário/dataset: TP=30 FP=0 FN=0 TN=3. Qualquer violação vale detecção; não comprova classificação correta do tipo de incidente nem generalização. Manifesto lido somente depois do detector/persistência."
    },
    {
      "criterion": "AC-3",
      "met": true,
      "evidence": "Testes confirmaram freshness em fonte vazia, timezone UTC equivalente a -03:00, corrupção sem raw payload, replay e rollback de recibo após commit no destino; upsert evita duplicação."
    },
    {
      "criterion": "AC-4",
      "met": true,
      "evidence": "Recibos SQLAlchemy em ledger separado usam SHA-256 do conteúdo e contexto (versão política v1, run_id, dataset, records, relógio e identidade do destino). Teste mesmo output+novo banco processou 33 batches; replay no mesmo destino pulou 33."
    },
    {
      "criterion": "AC-5",
      "met": true,
      "evidence": "CLI --spark executou SDP real em warehouse novo /tmp/val-001-spark-e2e/spark/sdp-6dv9lil8/spark-warehouse, leu Gold e persistiu 3 grupos run-232c2cbd2d67a414 no SQLite. Banco reaberto: 36 runs e 36 incidentes. Gold tem 4 aceitos, 0 quarentena e 4 IDs únicos em cada dataset; orders média=2.75."
    },
    {
      "criterion": "AC-6",
      "met": true,
      "evidence": "read_gold exige grupo único, máximo 5000 grupos e inclui todos os part files; testes rejeitam ausência/duplicidade. CLI trata falha de Spark com mensagem e caminho de log. Spark usa warehouse novo sem apagar outputs anteriores."
    },
    {
      "criterion": "AC-7",
      "met": true,
      "evidence": "78 testes passaram e 6 integrações Spark legadas puladas; Ruff, format, mypy 29 arquivos e poetry check passaram."
    },
    {
      "criterion": "AC-8",
      "met": true,
      "evidence": "Imagem Docker final sha256:045095d4dbdda6ff4e8bba9f1c105e945fd14642531104f16eac694b6c2cd33d executou experiment --spark non-root UID1000(dataops), network none, rootfs read-only, 2CPUs/4GiB, tmpfs /tmp1GiB e bind de diretório temporário próprio. Gold real persistiu 3 grupos; contêiner novo reabriu SQLite e confirmou36 runs/36 incidentes após replay33 pulados."
    }
  ],
  "validation": [
    {
      "command": "poetry run pytest -q",
      "result": "pass",
      "output_tail": "78 passed, 6 skipped in 0.95s"
    },
    {
      "command": "poetry run ruff check .",
      "result": "pass",
      "output_tail": "All checks passed!"
    },
    {
      "command": "poetry run ruff format --check .",
      "result": "pass",
      "output_tail": "49 files already formatted"
    },
    {
      "command": "poetry run mypy src",
      "result": "pass",
      "output_tail": "Success: no issues found in 29 source files"
    },
    {
      "command": "poetry check",
      "result": "pass",
      "output_tail": "All set!"
    },
    {
      "command": "poetry run dataops-ai experiment --output-dir /tmp/val-001-spark-e2e --database /tmp/val-001-spark.sqlite3 --spark",
      "result": "pass",
      "output_tail": "TP30 FP0 FN0 TN3; processed_batches33; Spark warehouse sdp-6dv9lil8. Parquet importado no SQLite."
    },
    {
      "command": "poetry run dataops-ai experiment --output-dir /tmp/val-001-spark-e2e --database /tmp/val-001-spark.sqlite3",
      "result": "pass",
      "output_tail": "processed_batches0 skipped_batches33; elapsed_seconds0.04643502399994759; banco reaberto confirmou 36 runs e 36 incidentes sem crescimento."
    },
    {
      "command": "git diff --check",
      "result": "pass",
      "output_tail": "sem erros"
    },
    {
      "command": "docker compose build app",
      "result": "pass",
      "output_tail": "Imagem dataops-ai:local construída, sha256:045095d4dbdda6ff4e8bba9f1c105e945fd14642531104f16eac694b6c2cd33d. Fontes SDP copiadas; usuário cadastrado UID/GID1000."
    },
    {
      "command": "docker run --rm --hostname localhost --network none --read-only --cpus 2 --memory 4g --env SPARK_USER=dataops --env JAVA_TOOL_OPTIONS='-Duser.home=/tmp -Duser.name=dataops' --env HOME=/tmp --tmpfs /tmp:rw,exec,nosuid,size=1g --mount type=bind,src=/tmp/val-001-docker-smoke,dst=/workspace/data dataops-ai:local experiment --output-dir /workspace/data/experiment --database /workspace/data/incidents.sqlite3 --spark",
      "result": "pass",
      "output_tail": "TP30 FP0 FN0 TN3, skipped_batches33; Spark materializou /workspace/data/experiment/spark/sdp-4hmmwjfa/spark-warehouse. Exit0."
    },
    {
      "command": "docker run com mesmo bind temporário e --entrypoint /bin/sh: id; dataops-ai experiment; consulta SQLAlchemy dos runs/incidentes/Gold",
      "result": "pass",
      "output_tail": "uid=1000(dataops), gid=1000(dataops). Replay pulou33; SQLite reaberto no novo contêiner:36 runs/36 incidentes;3 grupos Gold com4 aceitos/0 quarentena/4 IDs; orders média2.75."
    },
    {
      "command": "docker compose config --quiet",
      "result": "pass",
      "output_tail": "Configuração final válida; UID/GID build e runtime parametrizados, HOME/Java temporários e hostname localhost."
    }
  ],
  "skipped_checks": [
    {
      "check": "6 integrações Spark legadas da tarefa LAKE-001",
      "reason": "São condicionadas aos warehouses daquela tarefa; E2E real --spark executado nesta tarefa e outputs conferidos separadamente.",
      "mandatory": false
    }
  ],
  "assumptions": [
    "Políticas e relógio são exclusivos do experimento sintético; alterar política exige incrementar versão v1 do contexto.",
    "Batch local dispensa Kafka: snapshots observados limitados, hash e recibo transacional atendem replay e retomada."
  ],
  "limitations": [
    "Matriz é binária por cenário/dataset, não mede precisão por tipo de regra nem tempo de detecção em produção.",
    "Ledger suporta apenas um executor local por banco. Commit do destino e recibo são em bancos separados: falha entre commits reexecuta upsert idempotente, não há transação distribuída.",
    "Contexto inclui relógio e destino; receipt com conteúdo igual não é nova medição de saúde. Rodada com novo relógio/política deve usar novo contexto e reavaliar.",
    "Identidade do destino é URL SQLite estável; apagar/recriar banco no mesmo caminho exige novo ledger/contexto.",
    "Execução Spark em sandbox exige autorização para loopback; tentativa inicial sem storage falhou, corrigida com diretório storage explícito em spec isolada.",
    "Smoke inicial com UID1000 sem entrada passwd falhou no Hadoop/Ivy; imagem foi corrigida com build args DATAOPS_UID/DATAOPS_GID e usuário dataops cadastrado. Sem alteração de permissões ampla no host.",
    "Compose requer DATAOPS_UID/DATAOPS_GID compatíveis com dono do bind local; defaults1000 atendem este ambiente. /tmp permite exec para bibliotecas nativas do Spark e é tmpfs limitado de1GiB.",
    "Tempo total de build não foi medido; não há alegação de desempenho de build."
  ],
  "blockers": [],
  "suggested_next": [
    "Documentação do produto permanece para a fase final."
  ]
}
```
