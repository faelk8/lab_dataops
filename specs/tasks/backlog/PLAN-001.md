# PLAN-001 · Definir a base técnica do laboratório

| Campo | Valor |
|---|---|
| Agente | orchestrator |
| Issue | #1 |
| Complexidade | padrao |
| Fase | fundamental |
| Etapa final | nenhuma |
| Prioridade | 1 |
| Depende de | nenhum |
| Paralelo com | nenhum |
| Caminhos próprios | `specs/foundation/**`, `specs/architecture/decisions.md`, `specs/tasks/backlog/PLAN-001.md`, `specs/tasks/reports/PLAN-001/**`, `specs/orchestration/**`, `specs/agents/orchestrator.md`, `specs/tasks/README.md`, `AGENTS.md`, `05_DATAOPS_AI_PROMPT_CODEX.md` |
| Altera lockfile | não |
| Executa sozinho | sim |

## Objetivo

Estabelecer requisitos, arquitetura proposta, compatibilidade, operação e critérios de validação do DataOps AI, distinguindo fatos do ambiente de decisões ainda sem prova.

## Contexto

Fonte do projeto: `05_DATAOPS_AI_PROMPT_CODEX.md`. Issue de planejamento: [#1](https://github.com/faelk8/lab_dataops/issues/1). Leia `specs/foundation/` e `specs/architecture/decisions.md`.

## Escopo

Inclui:
- Completar os entregáveis obrigatórios da fase fundamental em `specs/foundation/`.
- Consultar documentação oficial Spark e registrar versões locais e incompatibilidades observadas.
- Definir backlog sequencial com dependências por IDs/Issues; abrir cada Issue dependente após a tarefa anterior ser validada localmente.
- Registrar limitações no prompt local e no relatório versionado; a regra preexistente do `.gitignore` impede publicar o prompt sem enfraquecê-la.
- Configurar o fluxo aprovado pelo usuário: Issues para cada tarefa e uma única PR final após o projeto pronto; tarefas dependentes avançam após validação local, sem declarar entrega remota.

Não inclui: código produtivo, instalação de dependências, execução de pipeline, portal Sphinx, documentação final do produto ou sincronização com Jota.

## Entregáveis

- Requisitos, tecnologia, atividades, organização, arquitetura, operação e validação preenchidos.
- Decisões e propostas com estados distintos.
- Este backlog e relatório em `specs/tasks/reports/PLAN-001/attempt-2.md`.
- Prompt local atualizado com limitações, também registradas no relatório versionado.

## Critérios de aceitação

- AC-1 Ambiente/repositório registrados sem modificar alteração preexistente em `.gitignore`.
- AC-2 Fluxo offline, dados sintéticos, baseline determinístico e camadas SDP descritos.
- AC-3 Dependências/versões distinguem comprovado, proposto e pendente.
- AC-4 Plano sequencial explicita dependências entre Issues e critérios de validação do experimento; tarefas avançam após validação sem PR intermediária.
- AC-5 Limitações ficam no prompt local e no relatório versionado com comando e resultado resumido; `.gitignore` permanece intacto.
- AC-6 Nenhum código produtivo ou documentação de usuário foi produzido.
- AC-7 O orquestrador aceita tarefas dependentes validadas localmente sem PR intermediária; `completed` ainda exige a entrega final comprovada.

## Validação

```bash
node specs/orchestration/tasks.mjs sync
node specs/orchestration/tasks.mjs validate
node specs/orchestration/tasks.mjs ready
node --check specs/orchestration/tasks.mjs
git diff --check
```

Verificações técnicas já realizadas: `spark-pipelines --help` (falhou por dependência ausente), `docker info --format '{{.ServerVersion}}'` (daemon disponível), consulta às versões locais e às páginas oficiais SDP/Structured Streaming.

## Relatório de conclusão

Registrar critérios e saídas de comandos no relatório do executor; o agente raiz confere cada evidência antes de `validated`.
