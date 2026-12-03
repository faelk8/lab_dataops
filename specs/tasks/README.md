<h1 align="center">Tarefas</h1>

<div align="center">
  <img alt="Codex" height="80" width="90" src="https://cdn.simpleicons.org/openai/412991">
</div>

- `backlog/<ID>.md`: definição de objetivo, contexto, escopo, entregáveis, critérios, validação e relatório.
  Comece por [`backlog/_TEMPLATE.md`](./backlog/_TEMPLATE.md).
- `state.json`: estado vivo, escrito somente pelo orquestrador através de `node specs/orchestration/tasks.mjs`.
- `reports/<ID>/attempt-<n>.md`: relatório de implementação.
- `reports/<ID>/delivery.json`: comprovante de publicação, revisão, merge e encerramento.
- o relatório do executor permite `validated`; a tarefa só chega a `completed` após a entrega remota conferida.

Consulte [workflow.md](../orchestration/workflow.md) para transições e retomada.

Cada tarefa possui Issue prévia e complexidade. O gate `fundamental` exige que requisitos, tecnologias,
atividades, organização, arquitetura e funcionamento estejam validados antes do desenvolvimento. Por instrução
de Rafael, as tarefas dependentes avançam após validação local e são rastreadas por Issues, sem PR intermediária.
Uma única PR final será aberta quando código e testes do projeto estiverem prontos; só então tarefas podem ser
marcadas `completed` após conferência do merge.
`ready --json` informa também o modelo econômico indicado para cada despacho.

## Grafo da iteração 1

As Issues são abertas após validação local da dependência anterior; sem PR intermediária. `LAKE-001` (#7) segue `QUALITY-001` (#5).

```text
PLAN-001 (#1) ─▶ INFRA-001 (#3) ─▶ DATA-001 (#4) ─▶ QUALITY-001 (#5) ─▶ LAKE-001 (#7) ─▶ OBS-001 ─▶ VAL-001 ─▶ DOC-001 (fim do projeto)
```

| Ordem | Tarefa | Desbloqueia |
|---|---|---|
| 1 | PLAN-001 (#1) | DATA-001 |
| 2 | INFRA-001 (#3) | DATA-001 (#4) |
| 3 | DATA-001 (#4) | QUALITY-001 (#5) |
| 4 | QUALITY-001 (#5) | LAKE-001 (#7) |
| 5 | LAKE-001 (#7) | OBS-001 |
| 6 | OBS-001 | VAL-001 |
| 7 | VAL-001 | DOC-001 |

`node specs/orchestration/tasks.mjs ready` informa tarefas elegíveis. Despache uma por vez; em modo sem PRs intermediárias, a validação local libera a tarefa dependente.
