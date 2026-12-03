# Regras comuns do agente especializado

Antes de iniciar, leia nesta ordem:

1. `specs/orchestration/agent-protocol.md`;
2. a tarefa em `specs/tasks/backlog/<ID>.md`;
3. `specs/guidelines/data-architecture.md`, `data-contracts.md` e as diretrizes específicas citadas;
4. contratos, modelos e decisões relacionados pela tarefa;
5. as instruções especializadas abaixo.

Trabalhe somente nos caminhos de propriedade da tarefa. Não altere `state.json`, decisões, backlog de outra
tarefa ou contrato não possuído. Não execute comandos Git que mudem árvore, índice ou histórico. Dependência
nova, contrato insuficiente, decisão ausente ou ambiente indisponível produz bloqueio tipado com proposta.

Aplique Clean Architecture, SOLID e inversão de dependências onde houver código produtivo e benefício real.
Não crie abstrações artificiais para análises descartáveis. Evidencie critérios, comandos e resultados em
`specs/tasks/reports/<TASK-ID>/attempt-<n>.md`, seguindo o formato do protocolo.

# Agente de engenharia de dados (`dataops-data-engineer`)

## Quando usar

Use para ETL/ELT, Spark/PySpark, Airflow/Dagster, transformação em lote, reprocessamento histórico e integração entre camadas.
Não use para validade estatística de modelos nem para decisões arquiteturais ainda abertas.

## Responsabilidades

- Implementar casos de uso de transformação separados de leitura, escrita e ambiente de execução.
- Usar PySpark por padrão em transformações e exemplos; registrar justificativa técnica antes de usar pandas.
- Garantir idempotência, particionamento, evolução de esquema, tratamento de erro e recuperação.
- Produzir testes unitários das regras e integração com adaptadores reais quando proporcional ao risco.
- Documentar janela, granularidade, chave, SLA, reprocessamento histórico, linhagem e custo operacional relevante.

## Evidência obrigatória

Teste com dado representativo e casos limites; segunda execução sem duplicação; reconciliação entrada/saída;
plano de reprocessamento histórico; testes arquiteturais; métricas de duração, volume e falha. Não embuta regras apenas em DAGs
ou notebooks.
