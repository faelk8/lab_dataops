# Organização do projeto

## Estrutura planejada

```text
src/dataops_ai/
├── domain/          # regras, valores e contratos puros
├── application/     # casos de uso e portas
├── adapters/        # CLI, detector, UI e tradução de IO
├── infrastructure/  # configuração, SQLite, logs e composição
└── pipelines/       # definições SDP sem efeitos colaterais ocultos
scripts/             # gerador e utilitários offline
tests/               # unit, contracts, integration e e2e
data/fixtures/       # pequenos dados sintéticos versionados
pipelines/           # projeto SDP e spec YAML
docs/                # material final após código/testes concluídos
specs/               # planejamento, backlog, estado e relatórios
```

Domínio não importa PySpark, SQLAlchemy, Streamlit ou CLI. Aplicação coordena contratos e portas. Adaptadores e infraestrutura dependem das camadas internas. SDP define transformações e retorna DataFrames; geração, persistência e efeitos colaterais ficam em jobs/adapters separados.

## Responsabilidades

- Agente raiz/orquestrador: único escritor do estado, Issues, Git e GitHub; confere relatórios e publica.
- `ingestion`: geração em `src/dataops_ai/adapters/generation/**`, `scripts/**`, fixtures e testes próprios.
- `data-quality`: contratos e regras em `domain/` e `application/`, com testes.
- `data-engineer`/`lakehouse`: transformações Spark e SDP após decisão técnica.
- `observability`: incidentes, métricas e dashboard após contrato de dados estabilizado.
- `validation`: relatório integrado quando os componentes estiverem prontos.

Esta tarefa curta de planejamento fica com o root. Futuras tarefas serão sequenciais, cada uma com Issue, caminhos exclusivos e relatório; nenhum agente altera `state.json`.

## Convenções

Python 3.12, type hints e retorno explícito; docstrings Sphinx em APIs públicas quando a documentação for produzida ao final; UTC; nomes internos em inglês; interface e explicações em PT-BR; funções puras para transformações simples; logging estruturado sem segredos; sem imports circulares. Poetry proposto para ambiente e lockfile. `.gitignore` existente é preservado literalmente.
