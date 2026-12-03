# Dados locais e reconstrução

## Política de armazenamento

`data/` contém entradas sintéticas, manifestos, recibos, SQLite e Parquet de
execução. Esse diretório deve permanecer local e fora do rastreamento Git. As
regras adicionadas por Rafael ao `.gitignore` são invioláveis para todos os
agentes: não remover, reescrever, enfraquecer ou contornar com `git add -f`.

Se um arquivo já estava rastreado, a retirada autorizada usa `git rm --cached`;
o conteúdo local deve ser preservado e conferido antes/depois. Retirar um arquivo
da branch atual não reescreve commits históricos nem apaga cópias em branches
antigas. Reescrita de histórico exige autorização específica.

## Reconstrução sem fixtures versionadas

A forma recomendada usa `experiment`, que gera suas próprias fontes:

```bash
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3 --spark
```

Para apenas gerar dados e manter o manifesto separado:

```bash
poetry run dataops-ai generate --scenario normal --seed 42 --records-per-dataset 2 --output-dir data/fixtures/normal-v1
```

Com esses parâmetros, o gerador determinístico produz
`run-9f8795d29d3ff11a`; é a fixture referenciada como padrão em
`pipelines/silver_gold.py`. Para outro caminho, configure `DATAOPS_AI_INPUT_PATH`
com o caminho absoluto de `input/events.jsonl` antes de executar SDP.

## Diretórios da demo

| Caminho | Conteúdo |
| --- | --- |
| `data/demo.sqlite3` | snapshots, incidentes e anotações do painel |
| `data/demo/results.json` | matriz e decisões do experimento |
| `data/demo/receipts.sqlite3` | recibos de processamento por hash/contexto |
| `data/demo/run-*/input/events.jsonl` | observações fornecidas ao detector |
| `data/demo/run-*/reference/manifest.jsonl` | verdade do experimento, fora do detector |
| `data/demo/spark/sdp-*/spark-warehouse` | materializações Parquet isoladas |
| `data/demo/spark/sdp-*/spark.log` | log do processo Spark |

Faça backup dos bancos e anotações que deseja manter. Não há política automática
de retenção nem comando de limpeza destrutiva na CLI. Não copie dados reais para
a quarentena do laboratório sem uma política própria de acesso/sanitização.
