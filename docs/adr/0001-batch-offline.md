# ADR 0001 — Batch offline antes de streaming

Status: implementado. Issue: #11; evidências anteriores #7 e #9 quando aplicáveis.

## Contexto

Snapshots locais pequenos e necessidade de reprodução sem serviços externos.

## Decisão

Batch por hash/contexto com ledger e upsert idempotente; Kafka fica fora do MVP.

## Alternativas

Kafka/streaming acrescentaria infraestrutura e requisitos temporais não exercitados por esta fonte.

## Consequências

Apenas um executor por ledger; sem transação distribuída.

## Validação

Teste de replay e interrupção, 33 lotes pulados sem crescimento.
