# DataOps AI

<!-- spec-orchestration -->
## Orquestração

Arquitetura, convenções, tarefas e estado vivem em [`specs/`](./specs/README.md). Comece por esse diretório
e não reconstrua decisões já registradas.

- Desenvolvimento multiagente: invoque `$spec-orchestration` para iniciar ou retomar. O agente raiz cria
  subagentes especializados com `spawn_agent`; nomes esperados incluem
  `dataops_data_architect_<task>`, `dataops_ingestion_<task>`, `dataops_data_engineer_<task>`, `dataops_streaming_<task>`, `dataops_lakehouse_<task>`, `dataops_data_quality_<task>`, `dataops_observability_<task>`, `dataops_documentation_<task>`, `dataops_pr_review_<task>`.
- Somente o orquestrador altera `specs/tasks/state.json`, sempre por `node specs/orchestration/tasks.mjs ...`.
- Antes do planejamento, confirme o remoto GitHub. Se não existir, crie um repositório privado com o nome da
  pasta raiz. Consulte os labels existentes e crie a Issue de planejamento com os labels adequados; não crie
  labels novos sem autorização.
- Numere títulos de Issues por tipo: `[ATI-001]`, `[BUG-001]`, `[DOC-001]`. Consulte todas as Issues,
  inclusive fechadas, para calcular o próximo número de cada prefixo. Registre dependências por ID e #Issue.
- A fase `fundamental` levanta requisitos, tecnologias, atividades, organização, arquitetura e funcionamento.
  Neste projeto, desenvolvimento começa após a fase estar validada localmente.
- Somente o orquestrador altera Git ou GitHub. Toda tarefa e todo commit possuem Issue prévia; use `Refs #N`.
  Commits são pequenos, atômicos e separados por responsabilidade. Encerre a Issue após verificar o merge.
- Crie uma branch dedicada à Issue. Rafael autorizou integralmente commits, pushes e Issues deste projeto; não
  solicite aprovação repetida. Antes de commit e push, inventarie worktrees, arquivos alterados e índice; vincule
  cada arquivo a commit da Issue ou pendência explícita. Confirme SHA, commits e arquivos no diff remoto.
  Omissões impedem declarar a publicação.
- Por instrução de Rafael, não abra PR intermediária: acompanhe as tarefas por Issues e branches. Após todas as
  tarefas, código e testes estarem prontos, abra uma PR final e use o revisor independente. Só então integre,
  confira SHA e arquivos, encerre Issues e limpe branches. `validated` libera a próxima tarefa neste projeto;
  `completed` exige o relatório da integração final.
- O executor testa a própria tarefa e registra evidências; o orquestrador as confere sem agente validador por
  tarefa. Crie Sphinx ao fim do projeto somente quando Rafael pedir; sincronize dados do projeto com Jota
  por último somente quando ele pedir. Consulta e registro de preferências no banco Jota seguem disponíveis.
- Depois de abrir ou atualizar a Pull Request, o orquestrador cria um agente `pr-review` com
  `fork_turns: "none"` para revisar o par imutável de SHAs sem herdar conclusões dos implementadores.
  Ele aplica no próprio contexto a metodologia da skill `seguranca` e publica achados como code review.
  Qualquer achado devolve a PR para correção; verificação obrigatória impedida mantém o gate bloqueado.
- Após merge ou encerramento, confira PR, conteúdo integrado, árvore limpa e proteção da principal; remova
  branches locais e remotas concluídas sem trabalho exclusivo pendente. Preserve as demais.
- Use comentários em Issues e Pull Requests quando eles acrescentarem decisões, validações, limitações,
  mudanças de escopo ou próximos passos; não repita mecanicamente informações já visíveis.
- README e ADR são documentação contínua separada do Sphinx. Documentação utiliza o papel `documentation`
  e o padrão README da skill. O portal Sphinx é a documentação oficial, criado por último quando o projeto
  estiver pronto e Rafael pedir. Valide seu build com warnings tratados como erros quando disponível.
- O agente `documentation` pode usar geração de imagens para ilustrações didáticas. Salve o ativo em
  `docs/source/_static/images/`, inclua texto alternativo e legenda e prefira Mermaid para diagramas técnicos.
- O projeto executa em Docker. Código-fonte vive em `src/` e segue Clean Architecture, Clean Code, SOLID e
  inversão de dependências. Em dados e exemplos didáticos, use PySpark por padrão; pandas exige justificativa
  técnica explícita registrada na tarefa ou decisão.
- Persistência Python usa SQLAlchemy por uma abstração única: pool limitado, transação explícita e sessões
  sempre encerradas. Dados de entrada e saída são padronizados, validados e tipados.
- Decisões arquiteturais ficam em `docs/adr/NNNN-descricao-breve.md`; quando pedido ao fim do projeto,
  o Sphinx explica arquitetura, funcionamento, motivos e exemplos de comportamento como material de estudo.
- Python usa docstrings compatíveis com PEP 8/PEP 257, parâmetros tipados e retorno explícito, inclusive
  `-> None`; comentários registram intenção, regras ou pontos úteis à depuração.
- Tarefas simples usam `gpt-6-luna`, tarefas padrão `gpt-6.1-sol` e tarefas de alta complexidade
  `gpt-6-astra`, salvo indisponibilidade registrada.

## Preservação de ignore e dados locais

- Regra universal de Rafael para todos os agentes: nunca remover, reescrever ou enfraquecer regras existentes em `.gitignore`; nunca contornar com `git add -f`. Arquivos ignorados são entregues localmente.
- `data/` é exclusivamente local: gere fixtures e resultados pela CLI, não versione dados, bancos, Parquet, recibos nem placeholders dessa pasta. Se já rastreados, retire somente do índice com `git rm --cached`, preservando os arquivos locais.
- Todo despacho de subagente deve transmitir esta regra. Ela também vale para cópias de dados operacionais em outras pastas.
