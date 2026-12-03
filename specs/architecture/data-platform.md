# Arquitetura de dados

## Estado atual

Não existem fontes, schemas, pipelines, armazenamentos ou consumidores de dados implementados. Volume zero. O escopo prevê apenas dados sintéticos e locais. Classificação: fictício, não sensível. SLA, latência e custo medidos ainda não existem.

## Arquitetura-alvo

```mermaid
flowchart LR
  GEN[Fixtures seeded] --> RAW[Arquivos de entrada]
  RAW --> BR[Bronze: origem e metadados]
  BR --> SI[Silver: schema, dedupe e quarentena]
  SI --> GO[Gold: métricas por execução]
  GO --> DET[Detector]
  DET --> INC[Registro de incidentes]
  INC --> UI[Consumo local]
  TRUTH[Manifesto de experimento] --> VAL[Validador de resultados]
  DET --> VAL
```

Batch incremental é a proposta MVP. Sem catálogo, storage remoto ou broker. Linhagem liga `run_id`, dataset, evento, schema e estágio; métricas incluem freshness, volume, nulos, duplicatas, latência e rejeições. Recuperação é replay local idempotente; acesso fica restrito ao usuário do laboratório.

## Modelos

Entidades de negócio sintéticas: pedidos, pagamentos e produtos. Granularidade de eventos; `event_id` chave imutável, `dataset_id` identifica fonte e `run_id` identifica execução. `event_time` expressa tempo do evento; `ingested_at` expressa ingestão em UTC. Esquemas versionados e compatibilidade avaliada por cenário. Particionamento ainda será escolhido após medir o conjunto; não criar microarquivos desnecessários.

## Governança e operação

Owner é o mantenedor do laboratório. Dados são sintéticos, acesso local e retenção ligada ao workspace temporário; não há informação pessoal. Auditoria de cenários, sementes, versão e execução. RPO/RTO de produção e SLA não se aplicam; objetivo experimental é regenerar deterministicamente e validar por replay. Custos são locais e sem baseline medida.

## Decisões obrigatórias

Formato de tabelas, catálogo, semântica de entrega, política de schema e reprocessamento serão confirmados por PoC antes do pipeline SDP. Registrar decisões em `decisions.md`; não inferir métricas de custo ou desempenho.
