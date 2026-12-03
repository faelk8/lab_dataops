# Plano de atividades

## Marcos

| Marco | Resultado | Dependências | Validação |
|---|---|---|---|
| Fundamental | baseline técnica e backlog validados | Issue #1 | specs completas e `PLAN-001` validada |
| Desenvolvimento | gerador, contratos, detector e pipeline em fatias | fundamental validada localmente; Issues sequenciais | testes e relatórios por tarefa |
| Integração | componentes operando juntos | incrementos concluídos | contratos e ponta a ponta |
| Validação | entrega pronta | integração concluída | parecer independente |

## Atividades planejadas

| Ordem | ID | Issue | Resultado | Dependência | Estado |
|---:|---|---:|---|---|---|
| 1 | PLAN-001 | #1 | requisitos, compatibilidade, arquitetura, operação e estratégia de validação | nenhuma | validada localmente; aguarda integração final |
| 2 | INFRA-001 | #3 | ambiente Python, PySpark/SDP, Docker e CI | PLAN-001 | validada localmente; branch publicada |
| 3 | DATA-001 | #4 | contratos versionados e gerador sintético com manifesto independente | INFRA-001 (#3) | validada localmente; branch publicada |
| 4 | QUALITY-001 | #5 | regras determinísticas e estados do pipeline | DATA-001 (#4) | validada localmente; branch em desenvolvimento |
| 5 | LAKE-001 | criar após validação local da anterior | SDP Bronze/Silver/Gold e replays em Parquet | QUALITY-001 | aguardando gate |
| 6 | OBS-001 | criar após validação local da anterior | persistência local de incidentes e dashboard | LAKE-001 | aguardando gate |
| 7 | VAL-001 | criar após validação local da anterior | experimentos, matriz de confusão e smoke ponta a ponta | OBS-001 | aguardando gate |
| 8 | DOC-001 | criar ao terminar código e validação | documentação final e atualização do README/prompt | VAL-001 | etapa final |

Issues futuras não foram criadas: abrir cada Issue após a validação local de sua dependência. Registrar dependências pelos IDs e números das Issues; manter Issues abertas até a PR final integrar o projeto. Consultar o maior número existente por prefixo e reutilizar labels existentes.

## Ordem e paralelismo

Entrega sequencial por Issue: Issue, branch, execução/testes, conferência do raiz e publicação do commit. Não abrir PR intermediária. Depois de todas as tarefas e documentação final, abrir uma PR, revisar de forma independente, integrar, conferir arquivos, encerrar Issues e limpar branches. `validated` libera a dependência; somente a integração final marca `completed`.
