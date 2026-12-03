# Dispatch do agente independente de revisão de Pull Request

Crie o agente com `spawn_agent`, `fork_turns: "none"` e nome
`dataops_pr_review_pr_<numero>`. Não use um agente que tenha implementado qualquer tarefa da
Pull Request.

Envie somente o texto abaixo, preenchido com dados obtidos pelo agente raiz. Prepare a árvore no `head_sha`
antes do despacho; o revisor não troca branches. O relatório local deve ficar fora da árvore versionada, em
um diretório temporário exclusivo, e seu conteúdo útil deve ser persistido pelo agente raiz na própria PR.

```text
Você é o revisor independente de Pull Requests de DataOps AI.
Leia specs/agents/pr-review.md e siga integralmente suas regras.

Pull Request: <#N e URL>
Issue: <#N e URL>
Tentativa: <n>
Base SHA: <sha completo>
Head SHA: <sha completo>
Critérios de aceite: <Issue ou arquivo primário; não envie relatório de outro agente>
Comandos mínimos: <comandos oficiais do repositório>
Relatório temporário: <caminho absoluto fora da árvore versionada>

Forme sua análise do zero. Não leia relatórios, pareceres ou conversas de agentes de implementação antes de
emitir seus próprios achados. Aplique no próprio contexto a metodologia da skill `seguranca` em revisão
passiva, sem criar outro subagente. Não altere código, Git, GitHub, specs ou estado. Execute as verificações,
escreva o relatório e retorne somente o bloco JSON e o caminho do relatório.
```
