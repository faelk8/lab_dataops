# Decisões, suposições e questões abertas

Estados: **accepted** (vigente), **proposed** (recomendado, aguarda aprovação) e **superseded**. Somente o
orquestrador, com o usuário, altera este arquivo. Agentes registram `decision_needed` quando faltar decisão.

## Decisões

| ID | Decisão | Estado | Origem |
|---|---|---|---|
| D-001 | O agente raiz do Codex invocado com `$spec-orchestration` é o orquestrador. Ele cria subagentes dinamicamente. Somente o orquestrador altera `state.json` por `node specs/orchestration/tasks.mjs`; subagentes escrevem relatórios. A concorrência é isolada por caminhos e recursos próprios | accepted | usuário, 2026-12-03 |
| D-002 | Somente o agente raiz altera Git ou GitHub. Toda tarefa e todo commit possuem Issue prévia e referência `Refs #N`; commits são pequenos e atômicos. Por orientação explícita de Rafael, tarefas do projeto são rastreadas por Issues e validadas sequencialmente sem PR intermediária; uma PR final integra o projeto completo. Nenhuma tarefa fica `completed` antes do merge final | accepted | usuário, 2026-12-03 |
| D-003 | Antes do planejamento, confirme o remoto GitHub. A fase `fundamental` é obrigatória e bloqueia desenvolvimento até todas as tarefas estarem validadas localmente | accepted | usuário, 2026-12-03 |
| D-004 | O projeto executa em Docker, aplica Clean Architecture, Clean Code, SOLID e inversão de dependências; SQLAlchemy é encapsulado com pool controlado e sessões sempre encerradas; contratos de dados são padronizados e tipados | accepted | usuário, 2026-12-03 |
| D-005 | Não produzir documentação de projeto antes de código e testes concluídos; documentação final fica na última etapa. Não sincronizar o projeto com Jota | accepted | usuário, 2026-12-03 |
| D-009 | Acompanhar desenvolvimento por Issues sem PR intermediária. Validar tarefas sequencialmente e abrir uma única PR final quando o projeto estiver pronto | accepted | usuário, 2026-12-03 |

## Suposições de produto

Implemente suposições vigentes como escritas e identifique-as no código (`// A-001: ...`). Mudanças passam
pelo orquestrador.

| ID | Suposição | Fundamentação |
|---|---|---|
| A-001 | Dados sintéticos e fixtures offline bastam às demonstrações MVP | prompt do projeto |
| A-002 | Batch atende ao valor didático inicial; Kafka pode ser postergado | prompt do projeto |

## Aprovações pendentes

| ID | Pergunta | Recomendação | Bloqueia |
|---|---|---|---|
| D-006 | Confirmar versões PySpark/Java e extras completos | fixar após `dry-run` e `run` | tarefa SDP |
| D-007 | SQLite + SQLAlchemy ou só arquivos para incidentes | iniciar com SQLite se replay comprovar idempotência | persistência |
| D-008 | Streamlit para dashboard | adotar se consumo de recursos for adequado | dashboard |

## Riscos

- **Árvore compartilhada:** agentes paralelos usam o mesmo checkout. Mitigação: propriedade estrita, nenhuma
  sobreposição e proibição de comandos Git que alterem árvore, índice ou histórico.
