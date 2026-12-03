# Arquitetura e qualidade de código

## Estrutura e dependências

Código produtivo vive em `src/` e segue a direção:

```text
infraestrutura/adaptadores -> aplicação -> domínio
```

- domínio contém regras e tipos sem frameworks, banco, transporte ou Docker;
- aplicação contém casos de uso e portas pequenas;
- adaptadores traduzem HTTP, filas, arquivos, banco e serviços externos;
- infraestrutura configura frameworks e o ponto de composição;
- dependências concretas entram por injeção, não por importação no núcleo.

## Clean Code e SOLID

Nomes comunicam intenção; funções e classes têm responsabilidade coesa; erros preservam contexto; duplicação
de regra é removida na fonte canônica. Abstrações existem por variação real, fronteira externa ou teste, não
por cerimônia. Interfaces são pequenas e implementações preservam contratos, erros e garantias.

## Verificação

Plano de gates: `poetry run lint-imports` para dependências entre camadas; `poetry run ruff check .` e `poetry run ruff format --check .` para estilo; `poetry run mypy src` para tipos; `poetry run pytest` para comportamento. A configuração e os comandos passam a ser oficiais somente quando instalados e executados em tarefa de código.
