# INFRA-001 · Ambiente Python e Docker

| Campo | Valor |
|---|---|
| Agente | data-engineer |
| Issue | #3 |
| Complexidade | padrao |
| Fase | development |
| Etapa final | nenhuma |
| Prioridade | 1 |
| Depende de | PLAN-001 |
| Paralelo com | nenhum |
| Caminhos próprios | `pyproject.toml`, `poetry.lock`, `Dockerfile`, `compose.yaml`, `.dockerignore`, `.github/workflows/ci.yml`, `src/dataops_ai/**`, `tests/infrastructure/**`, `data/.gitkeep` |
| Altera lockfile | sim |
| Executa sozinho | sim |

## Objetivo

Entregar um ambiente Python reproduzível e uma imagem Docker local para desenvolver e executar o laboratório DataOps AI.

## Contexto

O ambiente disponível usa Python 3.12 e Java 21. O projeto usa PySpark 4.2.0 e Spark Declarative Pipelines. O extra `pyspark[pipelines]` instala dependências necessárias ao comando `spark-pipelines`, incluindo `grpcio-status` e PyYAML.

## Escopo

- Configurar Poetry, Python 3.12, dependências de runtime e ferramentas de desenvolvimento, lockfile e pacote CLI `dataops-ai`.
- Incluir `pyspark[pipelines]` e garantir que `spark-pipelines --help` funcione.
- Criar imagem Docker não-root e Compose para execução local, sem publicar portas ou buscar dados externos.
- Adicionar verificações de CI para instalação, lint, tipos e testes.
- Criar smoke test do CLI e do usuário não-root da imagem.

## Entregáveis

- `pyproject.toml` e `poetry.lock` reproduzíveis.
- Pacote mínimo `src/dataops_ai` com CLI `--version`.
- `Dockerfile`, `compose.yaml` e `.dockerignore`.
- Workflow CI e testes de infraestrutura.
- Relatório `specs/tasks/reports/INFRA-001/attempt-1.md` com comandos e resultados.

## Critérios de aceitação

1. Poetry valida e instala o lockfile em Python 3.12.
2. O extra de pipelines permite executar `spark-pipelines --help`.
3. O comando instalado `dataops-ai --version` retorna sucesso.
4. A imagem compila, executa o CLI e usa usuário sem privilégios.
5. Compose valida e executa o serviço sem porta publicada e sem exigir rede externa em runtime.
6. CI executa pytest, Ruff e mypy.
7. Não há segredos, dados reais ou artefatos de build versionados.

## Validação

Executar e registrar evidência para: `poetry check`, `poetry install --sync`, `poetry run spark-pipelines --help`, `poetry run pytest`, `poetry run ruff check .`, `poetry run mypy src`, `docker compose config`, `docker compose build`, `docker compose run --rm app dataops-ai --version` e `docker compose run --rm app id -u`.

## Relatório de conclusão

O executor registra arquivos alterados, comandos executados e resultados, limitações ambientais, decisões e eventuais bloqueios. O agente raiz confere independentemente as evidências e atualiza o estado da tarefa para validada.
