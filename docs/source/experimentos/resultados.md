# Resultados medidos e interpretação

A tarefa VAL-001 executou seed 42, quatro registros base por dataset e relógio
`2025-01-01T01:00:00Z`. São 11 cenários por três datasets: 33 decisões.
A verdade do manifesto é lida depois da avaliação/persistência operacional.

| Verdade sintética | Detectou violação | Não detectou |
| --- | ---: | ---: |
| falha esperada | TP 30 | FN 0 |
| normal esperado | FP 0 | TN 3 |

A unidade é **cenário/dataset** e qualquer violação conta como detecção.
Não é matriz multiclasse de causa/tipo de incidente. Uma regra diferente da
falha esperada também pode contar como TP. Não há estimativa estatística de
produtividade, generalização ou garantia de 100% de eficácia em produção.

O relógio/políticas do experimento são explícitos: volume exatamente igual à base,
freshness até duas horas, atraso até cinco minutos, unicidade 1 e faixa monetária
entre 0 e 100000. Esses limites foram escolhidos para o experimento e não são SLA
universal para os domínios fictícios.

## Caminho real de Spark a SQLite

Com `--spark`, um lote normal adicional materializou quatro aceitos, zero
quarentenados e quatro IDs únicos em cada dataset. A média de quantidade de
pedidos foi 2,75. O SQLite reaberto continha 36 snapshots e 36 incidentes; três
snapshots adicionais guardavam as métricas Gold. Replay pulou os 33 recibos sem
crescimento de snapshots/incidentes. O mesmo comportamento passou em Docker.

`elapsed_seconds` mede a duração local do runner que o escreve. Não mede tempo
para detectar uma falha em produção, duração total de Spark ou ação humana.
O tempo total de build não foi medido. Custos financeiros não são calculados.

## Onde verificar

Os relatórios canônicos da execução estão em `specs/tasks/reports/VAL-001/` e
`specs/tasks/reports/LAKE-001/` no checkout. Os resultados regenerados ficam em
`data/demo/results.json` local. A ausência de `data/` no GitHub é intencional.
