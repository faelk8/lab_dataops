# Fluxo de orquestração

Como o backlog se transforma em código validado e como uma nova sessão retoma o estado.

## Mecanismo

- **Orquestrador:** agente raiz do Codex invocado com `$spec-orchestration`.
- **Implementadores:** subagentes criados dinamicamente com `spawn_agent`, conforme `specs/agents/<papel>.md`.
- **Estado:** `specs/tasks/state.json`, escrito somente pelo orquestrador através de `node specs/orchestration/tasks.mjs`.
- **Resultados persistentes:** relatórios em `specs/tasks/reports/<ID>/`, nunca apenas memória do chat.

## Ciclo de vida

Antes do ciclo, o orquestrador confirma o remoto GitHub ou cria um repositório privado com o nome da pasta e
abre a Issue de planejamento. A fase `fundamental` documenta requisitos, tecnologias, atividades, organização,
arquitetura e funcionamento. O gate impede qualquer desenvolvimento até sua conclusão validada.

```text
pending ──dependências concluídas──▶ ready ──despacho──▶ in_progress ──relatório e testes──▶ review ──conferência do raiz──▶ validated ──entrega comprovada──▶ completed
                                      ▲                     │                         │
                                      └──── retry ◀──────── failed ◀──────────────────┘
                                                            │
                                                         blocked
```

| Transição | Responsável | Evidência |
|---|---|---|
| `pending → ready` | orquestrador | dependências concluídas e nenhum bloqueio aberto |
| `ready → in_progress` | orquestrador | despacho persistido, sem conflito de caminho, recurso ou lockfile |
| `in_progress → review` | orquestrador | relatório `done` existente e critérios evidenciados |
| `in_progress → blocked` | orquestrador | relatório bloqueado e bloqueio registrado |
| `in_progress → failed` | orquestrador | relatório de falha ou tentativa interrompida |
| `review → validated` | orquestrador | critérios e testes aprovados no relatório do executor, `--verdict pass` |
| `validated → completed` | orquestrador | relatório de entrega com PR mesclada, arquivos na `main`, Issue fechada e branch removida |
| `review → failed` | orquestrador | falha descrita em `--note` e `--verdict fail` |
| `failed → ready` | orquestrador | nova tentativa aprovada dentro do limite |
| `blocked → ready` | orquestrador + usuário | resolução registrada |

`validated` e `completed` são estados diferentes. Consumidores aguardam `completed`.

## Laço de execução

1. Confirme repositório privado, Issue de cada tarefa e conclusão da fase `fundamental`.
2. Execute `node specs/orchestration/tasks.mjs validate` e corrija inconsistências.
3. Reconcilie relatórios e tentativas interrompidas.
4. Execute `node specs/orchestration/tasks.mjs ready`, escolha uma tarefa, marque-a `in_progress` e despache seu agente com o modelo indicado.
5. Confira diretamente os relatórios das tarefas em `review`; testes e critérios devem estar evidenciados.
6. Ao receber relatório, aplique `set <ID> validated --verdict pass`. `validated` confirma a implementação;
   o gerenciador não libera outra tarefa enquanto a entrega no GitHub estiver pendente.
7. Inventarie os worktrees e arquivos de código alterados; confira o índice e o destino de cada arquivo. Crie
   commits atômicos com `Refs #N` somente após validação, incluindo todos os arquivos da entrega. Após cada
   alteração aprovada por Rafael, envie os commits na branch da Issue e confira SHA, lista e conteúdo no remoto.
   Obtenha a aprovação de Rafael para cada alteração antes do push.
8. Termine o código, seus testes e a documentação pertinente à mudança. Crie ou atualize Sphinx ao fim do
   projeto somente se Rafael pedir; sincronize dados do projeto com Jota por último somente se ele pedir.
   Se ambos forem pedidos, faça Jota após Sphinx. Envie a branch e abra ou atualize a Pull Request sem merge.
   Compare todos os commits e arquivos com o diff remoto; omissões mantêm a entrega pendente.
   Se trabalho comum reabrir após uma etapa final, reabra primeiro as tarefas finais afetadas e refaça-as
   somente após novo pedido de Rafael.
9. Fixe `base_sha` e `head_sha` e despache um agente `pr-review` novo com `fork_turns: "none"`. Não lhe envie
   relatórios ou conclusões dos implementadores.
10. Para `request_changes`, o agente raiz publica os achados, devolve o trabalho para correção e repete toda a
    revisão no novo `head_sha`. Para `blocked`, mantém o gate pendente. Com `approve` sem checks obrigatórios
    omitidos e demais aprovações exigidas, integre a PR na `main`; confirme SHA e arquivos na `main` remota,
    encerre a Issue e remova a branch local e remota sem trabalho exclusivo. Grave em
    `specs/tasks/reports/<ID>/delivery.json` os SHAs da branch, PR, merge e `main`, arquivos conferidos,
    checks, parecer, estados da PR e Issue, limpeza da branch e comandos com saídas. Execute
    `node specs/orchestration/tasks.mjs set <ID> completed --delivery-report specs/tasks/reports/<ID>/delivery.json`.
11. Só calcule ou despache o próximo lote após `completed` para a tarefa anterior. Se houver PR,
    Issue, arquivo ou branch pendente, retome a entrega e registre o bloqueio. Pare quando não houver tarefa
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
