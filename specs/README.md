<h1 align="center">Especificações de DataOps AI</h1>

<div align="center">
  <img alt="Codex" height="80" width="90" src="https://cdn.simpleicons.org/openai/412991">
</div>

Fonte central de arquitetura, convenções, contratos, tarefas e estado de orquestração de DataOps AI.

**Retomar desenvolvimento:** abra o Codex na raiz e invoque **`$spec-orchestration`**. Para consultar o estado:
`node specs/orchestration/tasks.mjs status`, `node specs/orchestration/tasks.mjs ready` e `node specs/orchestration/tasks.mjs validate`.

| Caminho | Finalidade | Responsável |
|---|---|---|
| [foundation/](./foundation/) | Requisitos, tecnologias, atividades, organização, arquitetura e funcionamento | orchestrator + usuário |
| [architecture/overview.md](./architecture/overview.md) | Estrutura, fronteiras e fluxo de desenvolvimento | orchestrator |
| [architecture/decisions.md](./architecture/decisions.md) | Decisões, suposições, aprovações e riscos | orchestrator + usuário |
| [guidelines/](./guidelines/) | Convenções e testes por área | orchestrator |
| [agents/](./agents/) | Instruções do orquestrador, papéis executores e revisão independente de PR | orchestrator |
| [orchestration/workflow.md](./orchestration/workflow.md) | Ciclo de vida e retomada | orchestrator |
| [orchestration/agent-protocol.md](./orchestration/agent-protocol.md) | Entradas, regras, bloqueios e relatórios | orchestrator |
| [orchestration/tasks.mjs](./orchestration/tasks.mjs) | Ferramenta de estado | orchestrator |
| [tasks/README.md](./tasks/README.md) | Grafo, iterações e ondas | orchestrator |
| `tasks/backlog/*.md` | Uma especificação por tarefa | orchestrator |
| `tasks/state.json` | Estado vivo, alterado somente pela ferramenta | orchestrator |
| `tasks/reports/<ID>/` | Relatórios de implementação e validação | agente executor |

Fora de `specs/`, `AGENTS.md` direciona o Codex para este fluxo. Subagentes são criados dinamicamente pelo
agente raiz e recebem o arquivo de papel aplicável.

Cada executor testa sua tarefa; o orquestrador confere as evidências. Por instrução de Rafael, Issues rastreiam
o trabalho sem PR intermediária. Tarefas dependentes avançam após validação local; uma PR final será aberta
somente quando o projeto estiver pronto e revisada em contexto limpo. README e documentação do produto ficam
para a etapa final; não sincronizar dados do projeto com Jota. A consulta global de preferências continua ativa.

Após cada alteração validada, o agente raiz publica commits na branch da Issue e confere SHA/arquivos remotos.
`validated` libera tarefas downstream neste projeto; `completed` exige o relatório da PR final integrada,
Issues encerradas e branches limpas.

## Ordem de leitura

1. [visão geral](./architecture/overview.md);
2. [planejamento fundamental](./foundation/README.md);
3. [decisões](./architecture/decisions.md) e ADRs em `docs/adr/`;
4. arquivo do seu papel em [agents/](./agents/);
5. tarefa atual em `tasks/backlog/`.
