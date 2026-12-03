# Visão geral da arquitetura

O DataOps AI é um laboratório local para investigar confiabilidade e qualidade de dados. Estudantes/operadores criam lotes sintéticos e reproduzem falhas; o autor mantém contratos, detector e experimentos. A entrega será um pipeline batch offline e um painel com evidências. Decisões propostas e pendentes constam em [decisions.md](./decisions.md); suposições A-001/A-002 registram dados sintéticos e batch-first.

## Estrutura do repositório

```text
/
├─ src/dataops_ai/         domínio, aplicação, adaptadores, infraestrutura, pipelines
├─ scripts/                gerador e execução offline
├─ tests/                  unitários, contratos, integração e ponta a ponta
├─ data/fixtures/          amostras sintéticas pequenas
├─ pipelines/              spec e código SDP
├─ docs/                   documentação final depois do código e testes
├─ specs/                  planejamento, backlog e estado da orquestração
└─ AGENTS.md               orientação persistente
```

## Estado encontrado em 2026-12-03

Greenfield: `README.md` tem apenas o título; `05_DATAOPS_AI_PROMPT_CODEX.md` descreve o projeto; `gap.md` registra lacuna; não há `src/`, testes, dependências, compose ou documentação técnica prévia. Git tem `main` e remoto `origin`; existe alteração preexistente de usuário em `.gitignore`, preservada. `specs/` foi iniciado por esta tarefa.

## Arquitetura desejada

```mermaid
flowchart LR
  GEN[Gerador sintético] --> RAW[Arquivo do lote]
  RAW --> SDP[SDP: Bronze / Silver / Gold]
  SDP --> RULES[Detector determinístico]
  RULES --> DB[(Incidentes locais)]
  DB --> UI[Dashboard local]
  LABELS[Manifesto esperado separado] --> CHECK[Validação offline]
  RULES --> CHECK
```

Domínio e casos de uso permanecem sem dependência de frameworks, banco e transporte. SDP organiza o grafo e recebe DataFrames; efeitos externos ocorrem em adapters/jobs. Persistência e UI são propostas, não decisões confirmadas. Sem ADR técnico final até PoC.

### Responsabilidades e fronteiras

| Área | Possui | Não deve |
|---|---|---|
| Domínio | estados, contratos e regras puras | importar Spark, SQLAlchemy, UI ou filesystem |
| Aplicação | casos de uso, DTOs e portas pequenas | depender de implementação concreta |
| Adaptadores | CLI, geração, detector e UI | incorporar regras canônicas duplicadas |
| Infraestrutura | composição, configuração, armazenamento, logs | vazar dependências externas para domínio |
| Pipelines | transformações DataFrame e grafo SDP | chamar HTTP, fazer writes ocultos ou `collect` amplo |

## Fluxo de desenvolvimento

```bash
# comandos definitivos dependem da Issue/ambiente validados
poetry install
poetry run pytest
docker compose up --build
```

Os comandos ainda não existem como implementação testada; não usar como quickstart antes de validar. Banco eventual usará SQLAlchemy centralizado, sessões curtas e transações fechadas em todos os caminhos. Dados terão contratos tipados, timestamps UTC e replays idempotentes.

## Fluxo de testes

Consulte [testing.md](../guidelines/testing.md). O mínimo inclui domínio, contratos, separação de rótulos, `spark-pipelines dry-run` e `run`, leitura Gold, replay, idempotência e smoke offline.
