# DATA-001 — tentativa 1

```json
{
  "task_id": "DATA-001",
  "issue": "#4",
  "complexity": "padrao",
  "model": "gpt-6.1-sol",
  "attempt": 1,
  "agent": "data-engineer",
  "status": "done",
  "summary": "Contratos 1.0 para pedidos, pagamentos e produtos; gerador offline determinístico com 11 cenários; input e manifesto de verdade em JSONL separado; CLI e fixture normal compacta.",
  "files_changed": [
    {"path": "src/dataops_ai/domain/__init__.py", "change": "added"},
    {"path": "src/dataops_ai/domain/contracts/__init__.py", "change": "added"},
    {"path": "src/dataops_ai/domain/contracts/events.py", "change": "added"},
    {"path": "src/dataops_ai/infrastructure/generation/__init__.py", "change": "added"},
    {"path": "src/dataops_ai/infrastructure/generation/generator.py", "change": "added"},
    {"path": "src/dataops_ai/cli.py", "change": "modified"},
    {"path": "scripts/generate_demo_data.py", "change": "added"},
    {"path": "tests/contracts/test_event_contracts.py", "change": "added"},
    {"path": "tests/unit/generation/test_cli_generate.py", "change": "added"},
    {"path": "tests/unit/generation/test_generator.py", "change": "added"},
    {"path": "data/fixtures/normal-v1/run-9f8795d29d3ff11a/input/events.jsonl", "change": "added"},
    {"path": "data/fixtures/normal-v1/run-9f8795d29d3ff11a/reference/manifest.jsonl", "change": "added"},
    {"path": "specs/tasks/reports/DATA-001/attempt-1.md", "change": "added"}
  ],
  "acceptance": [
    {"criterion": "AC-1", "met": true, "evidence": "`test_same_seed_and_parameters_generate_identical_artifacts` compara resultado completo; `test_same_seed_writes_byte_identical_files_to_independent_directories` compara bytes dos dois JSONL."},
    {"criterion": "AC-2", "met": true, "evidence": "Input fica em `input/events.jsonl`; manifesto fica em `reference/manifest.jsonl`. Testes confirmam `expected_incident_type` e `seed` ausentes da entrada. Duplicatas repetem `event_id` no input e mantêm uma linha de referência única."},
    {"criterion": "AC-3", "met": true, "evidence": "Manifesto contém dataset_id, run_id, event_id, event_time, ingested_at, schema_version, expected_incident_type e seed. Validador rejeita datas impossíveis e timestamps sem UTC Z; teste de atraso confirma `ingested_at` igual entre input e referência."},
    {"criterion": "AC-4", "met": true, "evidence": "23 testes cobrem normal, duplicatas, drift aditivo/incompatível, nulos, atraso, ausência da fonte, pico/queda de volume, outlier e corrupção JSON; entrada e labels nunca são combinados."},
    {"criterion": "AC-5", "met": true, "evidence": "Fixture offline contém 6 eventos fictícios (2 por domínio); a reexecução substitui arquivos e não acumula conteúdo."},
    {"criterion": "AC-6", "met": true, "evidence": "`poetry run dataops-ai generate` e `scripts/generate_demo_data.py` geram apenas arquivos locais; não há chamadas de rede ou dependências novas."},
    {"criterion": "AC-7", "met": true, "evidence": "Pytest, Ruff, formatação, mypy, --version, healthcheck e `generate --help` passaram."}
  ],
  "validation": [
    {"command": "poetry run ruff check src tests scripts", "result": "pass", "output_tail": "All checks passed!"},
    {"command": "poetry run ruff format --check src tests scripts", "result": "pass", "output_tail": "12 files already formatted"},
    {"command": "poetry run mypy src", "result": "pass", "output_tail": "Success: no issues found in 7 source files"},
    {"command": "poetry run pytest", "result": "pass", "output_tail": "23 passed in 0.02s"},
    {"command": "poetry run dataops-ai --version", "result": "pass", "output_tail": "dataops-ai 0.1.0"},
    {"command": "poetry run dataops-ai healthcheck", "result": "pass", "output_tail": "código de saída 0"},
    {"command": "poetry run dataops-ai generate --help", "result": "pass", "output_tail": "Apresenta seed, 11 cenários, dataset, quantidade, instante e diretório de saída."},
    {"command": "poetry run dataops-ai generate --seed 42 --records-per-dataset 2 --output-dir data/fixtures/normal-v1", "result": "pass", "output_tail": "run_id run-9f8795d29d3ff11a; 6 eventos de entrada; 6 rótulos de referência."},
    {"command": "python scripts/generate_demo_data.py --seed 52 --records-per-dataset 1 --output-dir /tmp/dataops-ai-script-smoke-plain", "result": "pass", "output_tail": "3 entradas e 3 referências em arquivos/diretórios separados; sem `expected_incident_type` no input."},
    {"command": "node specs/orchestration/tasks.mjs validate", "result": "pass", "output_tail": "ok: 3 tarefa(s) consistente(s), 0 aviso(s)"},
    {"command": "git diff --check", "result": "pass", "output_tail": "sem erros de whitespace"}
  ],
  "skipped_checks": [],
  "assumptions": [
    "Valores monetários do JSONL são strings decimais com duas casas para preservar centavos sem ponto flutuante binário.",
    "`source_outage` e `corrupted_file` geram input vazio/inválido e mantêm o evento esperado somente no manifesto externo.",
    "A fixture versionada usa seed 42, dois eventos por dataset e cenário normal; todos os dados são sintéticos."
  ],
  "limitations": [
    "Os contratos validam campos, nulabilidade, tipos JSON, dataset, schema_version e UTC; limites de volume/faixa, relações entre domínios, detector e política de quarentena pertencem a tarefas posteriores.",
    "O cenário aditivo usa schema_version 1.1 e um campo extra, mas a compatibilidade permanece não declarada no contrato 1.0 até uma tarefa de evolução aprovar essa versão."
  ],
  "blockers": [],
  "suggested_next": [
    "QUALITY-001 pode aplicar regras determinísticas sobre os contratos e fixtures gerados, mantendo o manifesto fora do caminho do detector."
  ]
}
```

## Notas da implementação

- O gerador usa Python padrão e serialização JSONL porque esta fatia cria fixtures pequenas e determinísticas, sem transformações tabulares distribuídas; PySpark permanece a escolha para as transformações do pipeline nas tarefas SDP.
- Durante o desenvolvimento, o teste de outlier inicialmente assumia que todos os domínios tinham `unit_price`; pagamentos usam `amount`. O teste foi ajustado para verificar o campo monetário de cada contrato e a suíte final passou.
- A importação direta do pacote em `scripts/generate_demo_data.py` requer carregar `src/`; o wrapper inclui o caminho do projeto para permitir execução direta com Python, e o smoke do script passou.
