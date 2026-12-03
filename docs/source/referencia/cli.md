# Comandos da CLI

Todos os comandos usam `poetry run dataops-ai` no checkout ou o entrypoint
`dataops-ai` dentro da imagem. Consulte `--help` em cada subcomando.

| Comando | Entrada/efeito |
| --- | --- |
| `--version` | versão do pacote |
| `healthcheck` | confirma que o processo responde, sem medir saúde dos dados |
| `generate` | seed/cenário/dataset; escreve JSONL e manifesto separados |
| `experiment` | gera, avalia e persiste 33 unidades; `--spark` adiciona lote normal SDP |
| `evaluate` | JSONL observado + política JSON + relógio explícito; persiste resultado |
| `incidents init` | aplica migrações no banco selecionado |
| `incidents list` | lista incidentes por run/dataset/status/severidade com limite |
| `incidents annotate` | registra ação humana para ID completo |
| `incidents dashboard` | inicia Streamlit no IP/porta escolhidos, loopback por padrão |

## Gerador

```bash
poetry run dataops-ai generate --scenario duplicates --dataset orders --seed 42 --records-per-dataset 10 --output-dir data/gerados
```

Cenários: `normal`, `duplicates`, `schema_drift_additive`,
`schema_drift_incompatible`, `nulls_out_of_contract`, `late_arrival`,
`source_outage`, `volume_spike`, `volume_drop`, `outlier`, `corrupted_file`.
`--event-start` aceita ISO com timezone e o gerador normaliza para UTC.

## Avaliação independente

Crie política local explícita, por exemplo `data/orders-policy.json`:

```json
{
  "dataset_id": "orders",
  "rules": [
    {"name": "schema", "threshold": null, "severity": "error", "action": "investigar contrato", "owner": "qualidade"},
    {"name": "volume", "threshold": {"minimum": 1, "maximum": 100}, "severity": "error", "action": "verificar entrega", "owner": "ingestao"},
    {"name": "freshness", "threshold_seconds": 7200, "severity": "error", "action": "verificar atraso", "owner": "ingestao"}
  ]
}
```

Esses limites são somente um exemplo. Substitua `CAMINHO_INPUT` pelo JSONL gerado
e `RUN_ID` pelo identificador informado pelo gerador:

```bash
poetry run dataops-ai incidents init --database data/demo.sqlite3
poetry run dataops-ai evaluate --input CAMINHO_INPUT --policy data/orders-policy.json --evaluated-at 2025-01-01T01:00:00Z --run-id RUN_ID --database data/demo.sqlite3
```

`evaluate` espera objetos JSON válidos e não é o leitor tolerante de corrupção do
runner de experimento. `--gold-json` opcional aceita apenas medidas numéricas
finitas conhecidas, sem run/dataset/estado/manifesto no objeto.

## Consultas e anotações

```bash
poetry run dataops-ai incidents list --database data/demo.sqlite3 --dataset orders --status open --limit 100
poetry run dataops-ai incidents annotate --database data/demo.sqlite3 --incident-id ID_COMPLETO --action acknowledge --actor Rafael --note "Em investigação"
```

A listagem imprime prefixos dos IDs; copie o ID completo na evidência do painel
para anotar. Ações: `acknowledge`, `resolve`, `false_positive`. Uma nota tem no
máximo 500 caracteres. Consultas do repositório são limitadas a 5000 registros.
