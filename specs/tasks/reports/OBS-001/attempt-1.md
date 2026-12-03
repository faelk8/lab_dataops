# OBS-001 · tentativa 1

```json
{
  "task_id": "OBS-001",
  "issue": "#8",
  "complexity": "alta",
  "agent": "observability",
  "status": "done",
  "summary": "Implementado armazenamento local SQLAlchemy/Alembic, casos de uso idempotentes, CLI de avaliação e incidentes, anotações auditáveis e painel Streamlit offline. Revisão raiz endureceu entrada de métricas, sanitizou razões unknown, corrigiu filtros de dataset e desativou telemetry no Streamlit. A Issue remota não foi criada porque o conector respondeu HTTP 403 e o token local gh está inválido. Issue #8 criada pelo gh autenticado fora do sandbox; bloqueio resolvido.",
  "files_changed": [
    {
      "path": "pyproject.toml",
      "change": "added SQLAlchemy, Alembic e Streamlit runtime dependencies"
    },
    {
      "path": "poetry.lock",
      "change": "updated locked dependencies"
    },
    {
      "path": "Dockerfile",
      "change": "copies Alembic config and migrations into runtime image"
    },
    {
      "path": "alembic.ini",
      "change": "added explicit migration configuration"
    },
    {
      "path": "migrations/env.py",
      "change": "added Alembic environment using application connection"
    },
    {
      "path": "migrations/versions/0001_incident_store.py",
      "change": "added initial schema migration"
    },
    {
      "path": "src/dataops_ai/application/incidents/service.py",
      "change": "added evaluation persistence and annotation use cases"
    },
    {
      "path": "src/dataops_ai/application/incidents/dashboard.py",
      "change": "added testable run/dataset filter and active incident count"
    },
    {
      "path": "src/dataops_ai/application/quality/policy_config.py",
      "change": "added strict JSON policy loader for explicit evaluation thresholds"
    },
    {
      "path": "src/dataops_ai/domain/incidents/models.py",
      "change": "added run, incident, action, and status domain models"
    },
    {
      "path": "src/dataops_ai/infrastructure/incidents/database.py",
      "change": "added bounded SQLAlchemy engine and transaction sessions"
    },
    {
      "path": "src/dataops_ai/infrastructure/incidents/models.py",
      "change": "added SQLAlchemy models"
    },
    {
      "path": "src/dataops_ai/infrastructure/incidents/migrations.py",
      "change": "added explicit Alembic upgrade entry point"
    },
    {
      "path": "src/dataops_ai/infrastructure/incidents/repository.py",
      "change": "added transactional idempotent repository, queries, and sanitizer"
    },
    {
      "path": "src/dataops_ai/dashboard/app.py",
      "change": "added local run/incident dashboard with filters and human actions"
    },
    {
      "path": "src/dataops_ai/cli.py",
      "change": "added evaluate and incidents init/list/annotate/dashboard commands"
    },
    {
      "path": "tests/integration/incidents/conftest.py",
      "change": "added temporary migrated SQLite fixture"
    },
    {
      "path": "tests/integration/incidents/test_incident_repository.py",
      "change": "added replay, state, unknown, annotation, reopen, and sanitization tests"
    },
    {
      "path": "tests/unit/incidents/test_observability_hardening.py",
      "change": "added whitelist/type, shared-run filter, and telemetry regressions"
    },
    {
      "path": "tests/infrastructure/test_incident_cli.py",
      "change": "added CLI-to-SQLite integration test"
    },
    {
      "path": "specs/tasks/backlog/OBS-001.md",
      "change": "added internal task specification; Issue association pending"
    },
    {
      "path": "specs/tasks/reports/OBS-001/attempt-1.md",
      "change": "added implementation report"
    }
  ],
  "acceptance": [
    {
      "criterion": "AC-1",
      "met": true,
      "evidence": "Teste de replay grava a mesma avaliação duas vezes e mantém uma linha por run/dataset/rule; uma nova run_id cria segundo run e incidente. A migração tem restrição única adicional."
    },
    {
      "criterion": "AC-2",
      "met": true,
      "evidence": "Teste grava os quatro estados healthy/degraded/failed/unknown; teste específico prova que run UNKNOWN sem incidente continua consultável."
    },
    {
      "criterion": "AC-3",
      "met": true,
      "evidence": "Ações acknowledge, false_positive e resolve são apendadas em incident_annotations. Teste compara observed/expected/evidence originais antes e depois das ações."
    },
    {
      "criterion": "AC-4",
      "met": true,
      "evidence": "Avaliação CLI recebe somente um JSONL observado e arquivo de política separado. Repositório remove padrões comuns de token/segredo, bearer e e-mail; razões UNKNOWN também passam pelo sanitizer. Métricas Gold aceitam somente whitelist de medidas numéricas finitas, rejeitando campos de manifesto/reference, strings e objetos aninhados. Testes cobrindo valores e sanitização passaram."
    },
    {
      "criterion": "AC-5",
      "met": true,
      "evidence": "Dashboard consulta QualityRun e Incident via repositório SQLite; filtro de estado cruza (run_id,dataset_id), e a métrica de ativos conta apenas incidentes da seleção já filtrada. Teste cobre mesmo run_id compartilhado por datasets diferentes e Streamlit inicia sem telemetry (`--browser.gatherUsageStats false`)."
    },
    {
      "criterion": "AC-6",
      "met": true,
      "evidence": "Servidor Streamlit iniciado pela CLI em 127.0.0.1 respondeu HTTP 200; Ctrl-C encerrou com código 0 sem traceback após ajuste raiz. `docker compose build app` passou; imagem final executou `incidents init --database /tmp/obs-001-container-final.sqlite3` e aplicou 0001_incident_store."
    },
    {
      "criterion": "AC-7",
      "met": true,
      "evidence": "Testes focados cobrem migração, CLI, replay, novos runs, estados, UNKNOWN, anotação, sanitização, persistência após descarte/recriação da engine, whitelist numérica, filtro por par run/dataset e telemetry. Suíte completa passou."
    }
  ],
  "validation": [
    {
      "command": "poetry add 'SQLAlchemy>=2.0,<3' 'alembic>=1.13,<2' 'streamlit>=1.40,<2'",
      "result": "pass",
      "output_tail": "Lockfile atualizado; SQLAlchemy 2.1.9, Alembic 1.20.1 e Streamlit 1.68.0 instalados."
    },
    {
      "command": "DATAOPS_AI_DB_PATH=/tmp/obs-001-schema.sqlite3 poetry run python -c '... upgrade_database(get_database())'",
      "result": "pass",
      "output_tail": "Alembic aplicou 0001_incident_store em SQLite temporário."
    },
    {
      "command": "poetry run pytest -q tests/integration/incidents tests/infrastructure/test_incident_cli.py",
      "result": "pass",
      "output_tail": "7 passed."
    },
    {
      "command": "poetry check",
      "result": "pass",
      "output_tail": "All set!"
    },
    {
      "command": "poetry run ruff check .",
      "result": "pass",
      "output_tail": "All checks passed!"
    },
    {
      "command": "poetry run ruff format --check .",
      "result": "pass",
      "output_tail": "42 files already formatted."
    },
    {
      "command": "poetry run mypy src",
      "result": "pass",
      "output_tail": "Success: no issues found in 24 source files."
    },
    {
      "command": "poetry run pytest -q",
      "result": "pass",
      "output_tail": "63 passed, 6 skipped in 0.42s; skips são as integrações Spark condicionadas a warehouses temporários."
    },
    {
      "command": "poetry run dataops-ai --help",
      "result": "pass",
      "output_tail": "Mostra generate/evaluate/incidents."
    },
    {
      "command": "poetry run dataops-ai incidents dashboard --help",
      "result": "pass",
      "output_tail": "Mostra opções database/host/port; host default declarado 127.0.0.1."
    },
    {
      "command": "poetry run python -c 'from dataops_ai.dashboard.app import main; print(main.__name__)'",
      "result": "pass",
      "output_tail": "main; módulo Streamlit importa sem iniciar UI durante import."
    },
    {
      "command": "poetry run pytest -q tests/unit/incidents/test_observability_hardening.py tests/integration/incidents/test_incident_repository.py",
      "result": "pass",
      "output_tail": "Regressões de whitelist Gold, valores finitos, rejeição de metadados, sanitizer de unknown_reasons, filtro por run/dataset e contagem ativa passaram."
    },
    {
      "command": "poetry run ruff check .",
      "result": "pass",
      "output_tail": "All checks passed após as correções raiz."
    },
    {
      "command": "poetry run ruff format --check .",
      "result": "pass",
      "output_tail": "42 files already formatted."
    },
    {
      "command": "poetry run mypy src",
      "result": "pass",
      "output_tail": "Success: no issues found in 25 source files."
    },
    {
      "command": "poetry check",
      "result": "pass",
      "output_tail": "All set!"
    },
    {
      "command": "poetry run pytest -q",
      "result": "pass",
      "output_tail": "72 passed, 6 skipped in 0.46s; os skips são integrações Spark condicionadas às saídas temporárias."
    },
    {
      "command": "poetry run streamlit run --help",
      "result": "pass",
      "output_tail": "CLI oficial Streamlit 1.68.0 reconhece `--browser.gatherUsageStats BOOLEAN`, usado pelo comando dataops-ai."
    },
    {
      "command": "git diff --check",
      "result": "pass",
      "output_tail": "sem erros de whitespace."
    },
    {
      "command": "docker compose build app",
      "result": "pass",
      "output_tail": "Imagem dataops-ai:local construída com Alembic config e migrations."
    },
    {
      "command": "docker compose run --rm app incidents init --database /tmp/obs-001-container-final.sqlite3",
      "result": "pass",
      "output_tail": "Container aplicou 0001_incident_store e confirmou database initialized."
    },
    {
      "command": "poetry run dataops-ai incidents dashboard --database /tmp/obs-001-http.sqlite3 --host 127.0.0.1 --port 18502 + curl local",
      "result": "pass",
      "output_tail": "Streamlit iniciado em 127.0.0.1:18502, HTTP 200; Ctrl-C finalizou o comando CLI com código 0."
    },
    {
      "command": "SPARK_LOCAL_IP=127.0.0.1 poetry run spark-pipelines dry-run --spec spark-pipeline.yml",
      "result": "pass",
      "output_tail": "Run is COMPLETED; SDP 4.2.0 importou as definições após mudanças do OBS-001."
    }
  ],
  "skipped_checks": [
    {
      "check": "Seis testes de integração Spark no comando de suíte padrão",
      "reason": "Requer os warehouses temporários produzidos pela execução LAKE-001 e suas variáveis DATAOPS_AI_*_OUTPUT; executaram e passaram na tarefa anterior.",
      "mandatory": false
    }
  ],
  "limitations": [
    "As seis verificações de saída Spark são condicionadas a warehouses temporários; outputs foram validados pela tarefa LAKE-001.",
    "As linhas de anotações humanas são append-only; replay atualiza last_seen e métricas do snapshot, preservando a evidência do primeiro incidente.",
    "O dashboard lê os snapshots avaliados e métricas Gold passadas pelo CLI; ele não executa Spark nem acessa o manifesto de referência."
  ],
  "blockers": [],
  "suggested_next": [
    "Executar experimento end-to-end após publicação desta tarefa."
  ]
}
```
