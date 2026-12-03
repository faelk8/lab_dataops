# DOC-001 · tentativa 1

```json
{
  "task_id": "DOC-001",
  "issue": "#10",
  "attempt": 1,
  "agent": "documentation",
  "status": "done",
  "summary": "Guia solicitado de instalação, demo, dashboard, interação, Docker e limitações.",
  "acceptance": [
    {
      "criterion": "AC-1",
      "met": true,
      "evidence": "CLI help conferido; guia explica MVP funcional e pendências reais, caminhos e ações humanas."
    },
    {
      "criterion": "AC-2",
      "met": true,
      "evidence": "Demo criou 33 decisões e incidentes; CLI listou registros; painel local e Docker responderam HTTP 200."
    }
  ],
  "validation": [
    {
      "command": "poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3",
      "result": "pass",
      "output_tail": "33 processados, TP30 FP0 FN0 TN3."
    },
    {
      "command": "poetry run dataops-ai incidents list --database data/demo.sqlite3 --limit 3",
      "result": "pass",
      "output_tail": "3 incidentes listados."
    },
    {
      "command": "poetry run dataops-ai incidents dashboard --database data/demo.sqlite3 --port 8501; curl http://127.0.0.1:8501/",
      "result": "pass",
      "output_tail": "HTTP 200; painel local deixado ativo para Rafael."
    },
    {
      "command": "docker run com read-only, bind data e publish 127.0.0.1:18503:8501; curl local; docker stop dataops-comandos-smoke",
      "result": "pass",
      "output_tail": "HTTP 200; contêiner temporário encerrado."
    }
  ],
  "skipped_checks": [],
  "limitations": [
    "Guia não representa conclusão da revisão final ou documentação completa.",
    "Dados em data/demo e data/demo.sqlite3 são locais e não serão incluídos no commit.",
    "comandos.txt está coberto por regra preexistente de .gitignore; arquivo entregue localmente, sem remover regra ou forçar rastreamento."
  ]
}
```
