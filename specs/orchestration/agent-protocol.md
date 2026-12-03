# Protocolo dos agentes

Contrato entre orquestrador, implementadores e revisor independente de Pull Request.

## Entradas

O despacho informa ID, Issue, complexidade, modelo, tentativa, modo (`implement` ou `resume`) e relatório anterior quando
existir. O restante é lido no repositório:

1. `specs/agents/<papel>.md`;
2. `specs/tasks/backlog/<ID>.md`;
3. contratos, modelos, diretrizes, decisões e referências citados.

## Regras obrigatórias

- Trabalhe somente nos caminhos próprios da tarefa. Leitura é permitida.
- Nunca altere `state.json`, decisões, backlog alheio ou contrato não possuído.
- Trabalho útil fora do escopo entra em `suggested_next`.
- Sugira a categoria do commit (`feat`, `fix`, `docs`, `test`, `refactor`, `chore` ou `ci`) no relatório quando
  a entrega estiver concluída; informe a Issue; somente o agente raiz cria o commit.
- Tarefa com `Altera lockfile: não` não modifica lockfile; se necessário, registre bloqueio `environment`.
- Nunca execute `stash`, `checkout`, `reset`, `restore`, `clean`, `commit` ou `push` em subagente.
- Encerre processos iniciados e use recursos isolados definidos nas diretrizes.
- Não grave segredos ou dados sensíveis em código, log ou relatório.

## Bloqueios e pedidos de decisão

Pare e retorne `status: "blocked"` quando:

| Tipo | Situação |
|---|---|
| `contract_change` | contrato compartilhado não atende ou contradiz a tarefa |
| `decision_needed` | falta decisão arquitetural ou de produto |
| `dependency` | entrega anterior está ausente ou quebrada |
| `environment` | ferramenta, credencial, rede ou serviço está indisponível |

Todo bloqueio informa proposta concreta, custo e impacto. Trabalho válido já realizado permanece e é listado.

## Relatório de conclusão da implementação

Escreva `specs/tasks/reports/<ID>/attempt-<n>.md` e devolva o mesmo bloco JSON:

```json
{
  "task_id": "API-005",
  "issue": "#123",
  "complexity": "padrao",
  "model": "gpt-6.1-sol",
  "attempt": 1,
  "agent": "backend",
  "status": "done | blocked | failed",
  "summary": "Resumo objetivo do que existe.",
  "files_changed": [{ "path": "src/exemplo.ts", "change": "added | modified | deleted" }],
  "acceptance": [{ "criterion": "AC-1", "met": true, "evidence": "teste, comando ou captura" }],
  "validation": [{ "command": "npm test", "result": "pass | fail", "output_tail": "14 testes passaram" }],
  "skipped_checks": [{ "check": "teste e2e", "reason": "motivo", "mandatory": true }],
  "assumptions": ["A-007 aplicada"],
  "limitations": ["limitações conhecidas"],
  "blockers": [{ "type": "decision_needed", "description": "...", "proposal": "..." }],
  "suggested_next": ["trabalho posterior fora do escopo"]
}
```

`done` exige todos os critérios com evidência e testes obrigatórios aprovados. Isso permite `validated`, não
`completed`. O agente raiz produz `delivery.json` após conferir PR, merge, arquivos na `main`, Issue e branch.
Verificações opcionais omitidas
devem constar em `skipped_checks` com `mandatory: false`; qualquer omissão obrigatória impede conclusão.
O orquestrador confere o próprio relatório e registra a decisão, sem despachar um validador de tarefa.

## Comprovante de entrega

Após merge e conferência da `main` remota, o agente raiz grava
`specs/tasks/reports/<ID>/delivery.json`. Os SHAs são completos; `files` lista todos os arquivos esperados
na entrega, incluindo adições, modificações e remoções. `commands` registra comandos e saídas que sustentam
os campos. O gerenciador rejeita `completed` se faltar qualquer marco:

```json
{
  "task_id": "API-005",
  "issue": "#123",
  "attempt": 2,
  "repository": "exemplo/projeto",
  "branch": "feat/123-exemplo",
  "branch_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "pr_head_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "pr_number": 456,
  "pr_state": "MERGED",
  "merge_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "main_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "checks_passed": true,
  "review_approved": true,
  "files_verified": true,
  "files": ["src/exemplo.ts"],
  "commits": ["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"],
  "review_comment_id": 789,
  "issue_state": "CLOSED",
  "branch_removed": true,
  "commands": [{ "command": "gh pr view 456 --json mergedAt", "output": "mergedAt: ...", "result": "pass" }]
}
```

O exemplo mostra o formato, não constitui evidência real. Confira a lista de arquivos e os estados no GitHub
antes de preencher os campos. Ao aplicar `completed`, o gerenciador consulta a API do GitHub com `gh` e compara
PR, Issue, SHA da `main`, ausência da branch, commits, hashes de todos os arquivos na árvore da `main`, checks
registrados e comentário de revisão na própria PR. O comentário informado por `review_comment_id` deve conter
`verdict: approve`, `checks: pass` e `head: <SHA completo>`; publique o parecer independente nesse formato.
Falha de rede ou divergência bloqueia a transição. Use
`node specs/orchestration/tasks.mjs set <ID> completed --delivery-report <arquivo>`.

## Revisão independente da Pull Request

O relatório acima comprova uma tarefa antes do commit. Depois que a Pull Request reunir os commits, o agente
`pr-review` executa um gate transversal sobre o diff completo. Ele é criado com `fork_turns: "none"`, recebe
`base_sha` e `head_sha` e não lê relatórios ou conversas dos implementadores antes de formar sua análise.

Esse agente não usa o estado das tarefas e não escreve na árvore versionada. Seu relatório temporário segue o
contrato de `specs/agents/pr-review.md`; o agente raiz persiste o parecer na Pull Request. `approve` exige zero
achados e nenhuma verificação obrigatória omitida. `request_changes` devolve a PR para correção e novo
`head_sha`; `blocked` mantém o gate pendente até o ambiente permitir uma revisão completa.

## Evidências

- Registre comando exato e últimas linhas relevantes da saída.
- Toda verificação não executada aparece em `skipped_checks`.
- Teste instável conta como falha; repita uma vez e registre ambas as execuções.

## Mensagem de retorno

Retorne somente o bloco JSON e o caminho do relatório. Narrativa adicional fica no arquivo.

## Arquivos ignorados e dados locais

Todos os agentes preservam literalmente regras existentes do `.gitignore` e não usam `git add -f`. `data/` e cópias de dados operacionais ficam somente locais. Raiz confere rastreamento e diff remoto. Consulte AGENTS.md antes de agir.
