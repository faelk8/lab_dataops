# XXX-000 · Título curto no infinitivo

| Campo | Valor |
|---|---|
| Agente | data-architect |
| Issue | #000 |
| Complexidade | padrao |
| Fase | development |
| Etapa final | nenhuma |
| Prioridade | 5 |
| Depende de | nenhum |
| Paralelo com | nenhum |
| Caminhos próprios | `apps/exemplo/src/**`, `apps/exemplo/test/**` |
| Altera lockfile | não |
| Executa sozinho | não |

<!--
Copie para <ID>.md, preencha e execute `node specs/orchestration/tasks.mjs sync <ID>` e `node specs/orchestration/tasks.mjs validate`.
- Agente: papel configurado ou `orchestrator`; o executor testa sua própria tarefa.
- Issue: obrigatória e criada antes do trabalho; use `#123` ou a URL completa.
- Complexidade: `simples`, `padrao` ou `alta`; determina o modelo sugerido.
- Fase: fundamental, development, integration ou validation. Crie tarefa Sphinx ao fim do projeto somente
  quando Rafael pedir; crie sincronização de dados com Jota por último somente quando ele pedir. Se ambas
  forem solicitadas, Jota depende de Sphinx. Nada além de `fundamental` fica pronto
  até todo o planejamento fundamental estar concluído e validado.
- Etapa final: `nenhuma` para tarefas comuns, inclusive README e ADR; `sphinx` ou `jota` somente nas tarefas
  pedidas por Rafael e fora da fase `fundamental`. Tarefas `JOTA-*` exigem `jota`; backlogs antigos sem o campo
  preservam o gate anterior.
- Prioridade: menor número executa primeiro entre tarefas prontas.
- Depende de / Paralelo com: IDs separados por vírgula ou `nenhum`.
- Caminhos próprios: globs e recursos virtuais exclusivos entre crases.
- Altera lockfile: `sim` somente quando adicionar ou remover dependência.
- Executa sozinho: `sim` para contrato, schema, configuração raiz ou outro item compartilhado.
Remova este comentário.
-->

## Objetivo

Resultado em uma ou duas frases, não a atividade.

## Contexto

Links para decisões, contratos, modelo, diretrizes e referências.

## Escopo

Inclui:
- itens concretos e verificáveis.

Não inclui: trabalho adjacente e a tarefa responsável.

## Entregáveis

Arquivos, endpoints, componentes, migrações e testes.

## Critérios de aceitação

- AC-1 Comportamento observável e comprovável por comando.
- AC-2 ...

## Validação

```bash
# comandos exatos que o executor executará e registrará no relatório
```

## Relatório de conclusão

Relatório padrão definido no protocolo, além das evidências específicas desta tarefa.
