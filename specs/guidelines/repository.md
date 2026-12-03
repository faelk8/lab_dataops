# Diretrizes do repositório

## Idioma

Escreva instruções, documentação e mensagens destinadas a pessoas em português do Brasil. Preserve comandos,
identificadores, formatos de dados e nomes próprios quando a tradução prejudicar a precisão técnica.

## README

Todo `README.md` começa, na primeira linha, com `<h1 align="center">Título</h1>`. Logo abaixo, inclua um bloco
`<div align="center">` com um ou mais ícones relacionados ao projeto, cada um com texto alternativo, altura,
largura e origem explícitos.

## Git e GitHub

Somente o agente raiz cria issues e branches, prepara commits, abre pull requests ou executa push. Commits são
pequenos, atômicos, verificáveis e separados por responsabilidade. Use categorias como `feat`, `fix`, `docs`,
`test`, `refactor`, `chore` e `ci`. Não misture mudanças independentes nem reescreva histórico publicado sem
autorização explícita.

Antes do planejamento, se o projeto ainda não tiver repositório remoto, crie no GitHub um repositório privado
com o mesmo nome da pasta raiz, configure `origin` e confirme a visibilidade. Toda alteração começa por uma
Issue e todo commit inclui `Refs #<n>`. Encerre a Issue após conferir o merge. A Issue explica objetivo,
motivo, aceite e evidências. Não misture Issues diferentes no mesmo commit.

Antes de commit e push, confira worktrees, arquivos de código alterados e índice. Inclua em commits da Issue
todo código que pertence à entrega e reconcilie cada arquivo restante com outra PR ou pendência explícita.
Depois do push, confirme que commits e arquivos de código aparecem no diff remoto. Omissões impedem declarar
a publicação e a tarefa concluídas. Commits independentes de testes ou documentação continuam separados.

Após cada alteração aprovada por Rafael, envie o commit validado à branch da Issue e confira SHA e todos os
arquivos no remoto. Abra a PR após finalizar código, testes e documentação pertinente; a revisão independente
recai sobre o SHA final. Só avance à próxima tarefa após merge, conferência dos arquivos na `main` remota,
encerramento da Issue e limpeza segura da branch. Registre `validated` após os testes e `completed` somente
com o relatório de entrega remota.

## Arquitetura e código

Mantenha todo código-fonte em `src/`, seguindo Clean Architecture, Clean Code, SOLID e inversão de dependências
de forma proporcional ao projeto. Use `/home/rafael/Documentos/github/j-ai/src` como referência de organização.

Em processamento de dados, escolha PySpark por padrão, inclusive em exemplos de aprendizado. Use pandas
somente com justificativa técnica explícita registrada na tarefa ou decisão.

Em Python, módulos, classes, funções e métodos têm docstrings compatíveis com PEP 8/PEP 257, tipos de parâmetros e
retorno explícitos; declare `-> None` quando não houver retorno. Comente intenção, regras de negócio e pontos
úteis à depuração, sem apenas repetir o código.

O projeto executa em Docker. Quando Python usar banco relacional, utilize SQLAlchemy com engine e pool
centralizados, sessões curtas, transações explícitas e fechamento garantido. Padronize contratos de dados,
tipos, nulabilidade, enums, IDs, datas e serialização. Registre decisões em
`docs/adr/NNNN-descricao-breve.md`.

## Agentes e acompanhamento

Use `gpt-6-luna` em tarefas simples e focadas, `gpt-6.1-sol` no desenvolvimento regular e `gpt-6-astra`
somente em decisões e problemas de alta complexidade, quando disponível. Não crie múltiplos agentes quando a
tarefa for curta ou sequencial.
