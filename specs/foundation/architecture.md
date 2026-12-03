# Arquitetura planejada

## Contexto e comportamento

O operador escolhe dataset, seed, cenário e relógio controlado. O gerador grava lote e manifesto de verdade esperada em caminhos separados. O pipeline recebe apenas o lote, materializa Bronze, aplica schema, deduplicação e validações em Silver, e grava agregados/métricas em Gold. O detector lê indicadores sem rótulos, produz estados `healthy`, `degraded`, `failed` ou `unknown` e registra evidências. O dashboard consulta execuções e incidentes. Os rótulos entram somente na tarefa de validação, fora do detector.

## Componentes e fronteiras

- `domain`: estados, severidade, contratos e invariantes sem IO.
- `application`: casos de uso de geração/avaliação e interfaces para relógio, repositório e medições.
- `adapters`: CLI, fixtures, detector, apresentação e integração com SDP.
- `infrastructure`: composição, filesystem, SQLite, logs e configuração tipada.
- `pipelines`: funções SDP recebem fontes tabulares e retornam DataFrames; sem `collect` irrestrito, HTTP, escrita oculta ou mutação da sessão.

Dependências apontam para dentro: infrastructure/adapters -> application -> domain. SDP depende de contratos de entrada/saída, não do repositório de incidentes nem da interface.

## Contratos e dados

Manifesto do experimento: `dataset_id`, `run_id`, `event_id`, `event_time`, `ingested_at`, `schema_version`, `expected_incident_type`, `seed`. Fica fora do input do detector. Dados de negócio usam IDs estáveis, timestamps ISO-8601 em UTC, versão de schema e proveniência sintética. `run_id` identifica execução; replay é idempotente pela chave do evento e regra. Limites de nulidade, unicidade, faixa, freshness e volume pertencem ao contrato de cada dataset.

## Fluxo

```mermaid
flowchart LR
  GEN[Gerador sintético] --> RAW[Arquivos do lote]
  RAW --> BR[Bronze]
  BR --> SI[Silver: contrato, dedupe, quarentena]
  SI --> GO[Gold: qualidade por run_id]
  GO --> DET[Detector determinístico]
  DET --> INC[Incidentes locais]
  INC --> UI[Dashboard local]
  MAN[Manifesto separado] --> VAL[Validação de resultados]
  DET --> VAL
```

## Docker e recursos

Compose local deverá conter CLI/pipeline e dashboard só depois dos comandos serem validados. Imagem proposta: Python 3.12 com Java 21 compatível com PySpark; usuário sem privilégio, limites de CPU/memória, volume local explícito, bind só em loopback e healthcheck do dashboard. Sem broker ou banco servidor no padrão. Meta inicial de 2 CPUs e até 4 GiB; verificar com medida antes de afirmar. Build ainda pendente.

## Persistência

Proposta: Parquet para Bronze/Silver/Gold e SQLite para configuração/incidentes. SQLAlchemy 2.x com engine/sessionmaker centralizados, pool pequeno e transações delimitadas por caso de uso; sessão sempre fechada mesmo em erro. Incidente: `incident_id`, `run_id`, dataset, estado, severidade, regra, `first_seen`, `last_seen`, evidência sanitizada, hipótese, confirmação de falso positivo e resolução. Validar com replay; sem retenção automatizada ou exclusão destrutiva no MVP.

## Decisões pendentes

SDP versus Structured Streaming convencional, Parquet/SQLite e Streamlit são propostas. Confirmar por PoC com fixture: import SDP, `dry-run`, execução real, leitura Gold e replay idempotente. Não assumir Auto CDC, expectations nativas, Delta/Iceberg ou sinks sem prova na versão escolhida. Registrar ADR quando a implementação da decisão começar; documentação de projeto fica para o fim.
