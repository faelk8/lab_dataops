# ADR 0003 — Materialized views SDP e warehouses isolados

Status: implementado. Issue: #11; evidências anteriores #7 e #9 quando aplicáveis.

## Contexto

Fonte batch em Spark open source 4.2.0; reexecução no mesmo catálogo local colide com localização gerenciada.

## Decisão

Usar @dp.materialized_view e criar warehouse/storage novo por processo Spark.

## Alternativas

Writes imperativos exigiriam coordenar ordenação e persistência; recursos Databricks não são pressupostos.

## Consequências

Mais diretórios locais e retenção manual; Silver classificada requer filtro _is_valid.

## Validação

Dry-run e runs reais; comparação por schema/hash e E2E Gold→SQLite local/Docker.
