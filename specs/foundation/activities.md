# Plano de atividades

## Marcos

| Marco | Resultado | Dependências | Validação |
|---|---|---|---|
| Fundamental | baseline técnica e backlog validados | Issue #1 | specs completas e `PLAN-001` validada |
| Desenvolvimento | gerador, contratos, detector e pipeline em fatias | fundamental concluída; Issues sequenciais | testes e relatórios por tarefa |
| Integração | componentes operando juntos | incrementos concluídos | contratos e ponta a ponta |
| Validação | entrega pronta | integração concluída | parecer independente |

## Atividades planejadas

| Ordem | ID | Issue | Resultado | Dependência | Estado |
|---:|---|---:|---|---|---|
| 1 | PLAN-001 | #1 | requisitos, compatibilidade, arquitetura, operação e estratégia de validação | nenhuma | em execução |
| 2 | DATA-001 | criar após fechamento da #1 | contrato canônico e gerador sintético com manifesto independente | PLAN-001 | aguardando gate |
| 3 | QUALITY-001 | criar após fechamento da anterior | regras determinísticas e estados do pipeline | DATA-001 | aguardando gate |
| 4 | LAKE-001 | criar após fechamento da anterior | SDP Bronze/Silver/Gold e replays em Parquet | QUALITY-001 | aguardando gate |
| 5 | OBS-001 | criar após fechamento da anterior | persistência local de incidentes e dashboard | LAKE-001 | aguardando gate |
| 6 | VAL-001 | criar após fechamento da anterior | experimentos, matriz de confusão e smoke ponta a ponta | OBS-001 | aguardando gate |
| 7 | DOC-001 | criar ao terminar código e validação | documentação final e atualização do README/prompt | VAL-001 | etapa final |

Issues futuras não foram criadas: o gate exige integrar e encerrar a dependência antes de abrir a Issue seguinte. IDs e contadores por prefixo serão consultados no GitHub no momento da criação; labels existentes serão reutilizados.

## Ordem e paralelismo

Entrega sequencial por Issue: Issue, branch, execução/teste, conferência do raiz, aprovação do usuário antes de publicar, PR, revisão independente, merge, conferência de arquivos, encerramento e limpeza. Não há desenvolvimento antes de `PLAN-001` validada e entregue.
