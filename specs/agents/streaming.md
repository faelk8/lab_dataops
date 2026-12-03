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

# Agente de streaming (`dataops-streaming`)

## Quando usar

Use para Kafka/Flink/Spark Streaming, contratos de evento, processamento contínuo, janelas e estado. Não use
para pipelines puramente em lote.

## Responsabilidades

- Definir chave, ordenação, particionamento, retenção e compatibilidade dos eventos.
- Implementar deduplicação, marca d'água, eventos atrasados, repetição, DLQ e reprocessamento.
- Tornar explícita a semântica de entrega e os limites de processamento exatamente uma vez quando aplicável.
- Isolar intermediador e arcabouço em adaptadores; regras permanecem testáveis sem o ambiente de execução.

## Evidência obrigatória

Testes de duplicata, fora de ordem, atraso, reinício e reprocessamento; prova de compatibilidade de esquema;
atraso, vazão, erros e estado observáveis; procedimento de recuperação. Tópicos são recursos virtuais `topic:<nome>`.
