# Fluxo de orquestração

Como o backlog se transforma em código validado e como uma nova sessão retoma o estado.

## Mecanismo

- **Orquestrador:** agente raiz do Codex invocado com `$spec-orchestration`.
- **Implementadores:** subagentes criados dinamicamente com `spawn_agent`, conforme `specs/agents/<papel>.md`.
- **Estado:** `specs/tasks/state.json`, escrito somente pelo orquestrador através de `node specs/orchestration/tasks.mjs`.
- **Resultados persistentes:** relatórios em `specs/tasks/reports/<ID>/`, nunca apenas memória do chat.

## Ciclo de vida

Antes do ciclo, o orquestrador confirma o remoto GitHub e abre a Issue de planejamento. A fase `fundamental`
define requisitos, tecnologias, atividades, organização, arquitetura e funcionamento. Neste projeto, o gate
de desenvolvimento abre após a validação local da fase; `completed` ainda aguarda a integração final.

```text
pending ──dependências concluídas──▶ ready ──despacho──▶ in_progress ──relatório e testes──▶ review ──conferência do raiz──▶ validated ──PR final integrada──▶ completed
                                      ▲                     │                         │
                                      └──── retry ◀──────── failed ◀──────────────────┘
                                                            │
                                                         blocked
```

| Transição | Responsável | Evidência |
|---|---|---|
| `pending → ready` | orquestrador | dependências validadas/concluídas e nenhum bloqueio aberto |
| `ready → in_progress` | orquestrador | despacho persistido, sem conflito de caminho, recurso ou lockfile |
| `in_progress → review` | orquestrador | relatório `done` existente e critérios evidenciados |
| `in_progress → blocked` | orquestrador | relatório bloqueado e bloqueio registrado |
| `in_progress → failed` | orquestrador | relatório de falha ou tentativa interrompida |
| `review → validated` | orquestrador | critérios e testes aprovados no relatório do executor, `--verdict pass` |
| `validated → completed` | orquestrador | relatório da PR final mesclada, arquivos na `main`, Issues fechadas e branches removidas |
| `review → failed` | orquestrador | falha descrita em `--note` e `--verdict fail` |
| `failed → ready` | orquestrador | nova tentativa aprovada dentro do limite |
| `blocked → ready` | orquestrador + usuário | resolução registrada |

`validated` e `completed` são estados diferentes. Neste projeto, tarefas downstream dependem de `validated`; conclusão do projeto exige `completed` após a PR final.

## Laço de execução

1. Confirme remoto, Issue de cada tarefa e validação da fase `fundamental`.
2. Execute `node specs/orchestration/tasks.mjs validate` e corrija inconsistências.
3. Reconcilie relatórios e tentativas interrompidas.
4. Execute `node specs/orchestration/tasks.mjs ready`, escolha uma tarefa, marque-a `in_progress` e despache seu agente com o modelo indicado.
5. Confira diretamente os relatórios das tarefas em `review`; testes e critérios devem estar evidenciados.
6. Ao receber relatório, aplique `set <ID> validated --verdict pass`. No modo `defer_pr_until_final`,
   `validated` libera a próxima tarefa; o gerenciador mantém `completed` bloqueado até a entrega integrada.
7. Inventarie os worktrees e arquivos de código alterados; confira o índice e o destino de cada arquivo. Crie
   commits atômicos com `Refs #N` após validação, incluindo os arquivos da tarefa. Por instrução explícita de
   Rafael, use Issues durante o desenvolvimento, sem PR intermediária. Publique os commits na branch da tarefa,
   confira SHA/lista/conteúdo remoto e mantenha as Issues abertas até a integração final.
8. Avance para uma tarefa dependente depois de validada localmente; o gerenciador permite `validated` como
   dependência no modo `defer_pr_until_final`. `completed` continua bloqueado até existir entrega final integrada.
9. Termine o código e os testes do projeto. Produza documentação de produto somente no fim, conforme pedido;
   Jota não recebe sincronização do projeto. Depois de tudo pronto, abra uma única PR final, com todas as Issues
   relacionadas e os riscos/validações. Compare os commits e arquivos com o diff remoto.
10. Fixe `base_sha` e `head_sha` finais e despache um agente `pr-review` novo com `fork_turns: "none"`.
    Não lhe envie relatórios ou conclusões dos implementadores. Para `request_changes`, publique os achados,
    corrija e repita a revisão no novo SHA; `blocked` mantém a entrega pendente.
11. Com `approve` sem checks obrigatórios omitidos, integre a PR final na `main`; confirme SHA e arquivos,
    encerre as Issues e limpe branches sem trabalho exclusivo. Grave em
    `specs/tasks/reports/<ID>/delivery.json` os SHAs da branch, PR, merge e `main`, arquivos conferidos,
    checks, parecer, estados da PR e Issue, limpeza da branch e comandos com saídas. Execute
    `node specs/orchestration/tasks.mjs set <ID> completed --delivery-report specs/tasks/reports/<ID>/delivery.json`.
12. Só calcule ou despache o próximo lote após a tarefa anterior estar `validated`. Na etapa final, exija
    `completed` para todas as tarefas. Se houver arquivo ou branch pendente, retome e registre o bloqueio. Pare quando não houver tarefa
    pronta ou em execução; informe conclusão, bloqueios e próximos passos.

Toda mudança significativa de estado é persistida imediatamente.

## Gate da Pull Request

O agente raiz prepara a árvore exatamente no `head_sha`; o revisor não troca branches. O parecer considera o
diff completo `base_sha...head_sha`, a Issue, os critérios de aceite, o contexto do código e verificações
executadas pelo próprio revisor. Aprovação de tarefas individuais não substitui esse gate de integração.

O relatório local fica fora da árvore versionada para não alterar o SHA revisado. O agente raiz publica o
parecer na Pull Request. Se a conta não puder solicitar alterações formalmente na própria PR, publique um
comentário explicitamente bloqueante, mantenha a PR aberta e sem merge e encaminhe cada achado para correção.

## Retomada

Ao invocar `$spec-orchestration` novamente:

1. leia specs, decisões, fluxo e estado;
2. inspecione `git status`, alterações e entregáveis mencionados nos relatórios;
3. para cada tarefa não final:
   - `in_progress` com relatório: aplique o resultado;
   - `in_progress` sem relatório: marque falha por interrupção e retome em modo `resume`;
   - `review` com relatório do executor: confira critérios e testes, marque `validated` ou devolva com motivo;
   - `review` sem relatório: registre a inconsistência e retome o executor;
   - `validated`: retome a publicação e integração da mesma Issue antes de qualquer outra tarefa;
   - `completed` sem comprovante de entrega: registre a inconsistência e informe ao usuário;
4. execute `node specs/orchestration/tasks.mjs ready` e continue;
5. nunca refaça tarefa concluída sem motivo registrado;
6. encerre com `node specs/orchestration/tasks.mjs status`.
