<h1 align="center">DataOps AI</h1>
<p align="center"><img src="docs/source/_static/images/dataops.svg" alt="Banco de dados sintético do laboratório DataOps AI" width="64" height="64"></p>
<p align="center">Laboratório offline de contratos, qualidade de dados, Spark Declarative Pipelines e incidentes.</p>

## Propósito e estado real

Estudar como identificar dados inválidos, atrasados ou ausentes mesmo quando o job termina sem erro. O MVP gera pedidos, pagamentos e produtos sintéticos, injeta falhas, avalia políticas explícitas e permite investigar incidentes em um painel local.

O código do baseline e o E2E estão implementados e validados. Revisão/integração final das branches ainda são etapas distintas: este README não afirma merge na `main`. Não há LLM, Kafka, alertas externos, autenticação de produção ou monitoramento contínuo. As [limitações](docs/source/operacao/seguranca.md) são parte do escopo documentado.

## Primeiro uso

Na raiz do checkout, com Python 3.12 e Poetry:

```bash
poetry env use python3.12
poetry sync
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3
poetry run dataops-ai incidents dashboard --database data/demo.sqlite3
```

Abra **http://127.0.0.1:8501**. Filtre execução/dataset, consulte evidências e registre `acknowledge`, `resolve` ou `false_positive`. Ctrl+C para parar. A demo usa relógio simulado de janeiro de 2025, não o horário atual.

Para executar também o lote normal Spark e importar Gold (Java 17+):

```bash
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3 --spark
```

`data/` é **somente local** e não precisa vir do GitHub: a CLI recria entradas, manifestos, SQLite e Parquet. Regras do `.gitignore` de Rafael não podem ser removidas, enfraquecidas ou contornadas com `git add -f`. O guia [dados locais](docs/source/guia/dados.md) explica reconstrução e preservação.

## Docker

```bash
export DATAOPS_UID=$(id -u)
export DATAOPS_GID=$(id -g)
docker compose build app
docker compose run --rm app experiment --output-dir /workspace/data/demo-docker --database /workspace/data/demo-docker.sqlite3 --spark
poetry run dataops-ai incidents dashboard --database data/demo-docker.sqlite3
```

O build baixa dependências; a execução posterior processa offline, non-root, com rede `none`, raiz de leitura e limites de recursos. O Compose não publica portas. Veja [Docker e painel em contêiner](docs/source/guia/docker.md) para a alternativa com porta loopback.

## Fluxo e estrutura

```mermaid
flowchart LR
    GEN[Gerador sintético] --> OBS[Entrada observada]
    OBS --> DQ[Avaliação determinística]
    OBS --> SDP[Bronze / Silver / Gold SDP]
    DQ --> DB[SQLite de qualidade e incidentes]
    SDP --> DB
    DB --> UI[Dashboard e anotações]
    GEN --> REF[Manifesto separado]
    REF --> EXP[Comparação do experimento]
    DB --> EXP
```

- `src/dataops_ai/domain`: contratos, políticas e tipos.
- `src/dataops_ai/application`: avaliação, persistência de resultados e experimento.
- `src/dataops_ai/infrastructure`: gerador, SQLAlchemy/Alembic, recibos e Spark.
- `pipelines/`: definições SDP batch por materialized views.
- `docs/`: portal Sphinx, ADRs, runbook e rascunhos editoriais.
- `data/`: artefatos locais regeneráveis, fora do rastreamento Git.

## O que foi medido

A validação de código registrada passou **78 testes**, com **seis integrações condicionais Spark puladas** na suíte padrão; E2E Spark real foi conferido separadamente local e em Docker. Ruff e mypy passaram.

No experimento seed 42: 11 cenários × 3 datasets = 33 decisões binárias, com TP30/FP0/FN0/TN3. Qualquer violação conta como detecção; isso não comprova classificação do tipo de incidente, RCA ou eficácia em produção. O manifesto só é lido após o detector. Replay não duplicou os 33 lotes. Veja [resultados e limites](docs/source/experimentos/resultados.md).

## Documentação Sphinx

```bash
python -m pip install -r docs/requirements.txt
make -C docs html SPHINXOPTS="-E -a -W --keep-going"
python -m http.server 8000 --bind 127.0.0.1 --directory docs/build/html
```

Abra **http://127.0.0.1:8000**. Durante edição: `make -C docs live`. O Makefile prefere o Anaconda base local se existir; sobrescreva `PYTHON` para usar outro ambiente.

- [Instalação](docs/source/guia/instalacao.md), [demo](docs/source/guia/demo.md) e [Docker](docs/source/guia/docker.md).
- [SDP e replay](docs/source/arquitetura/sdp.md), [SQLite](docs/source/arquitetura/persistencia.md) e [ADRs](docs/adr/README.md).
- [CLI](docs/source/referencia/cli.md), [contratos](docs/source/referencia/contratos.md) e [runbook](docs/source/operacao/runbook.md).
- [Rascunhos de publicação e demonstração](docs/source/editorial/index.rst), sem publicação automática.

`comandos.txt` é um guia local de execução, mantido fora do Git por regra existente. Os comandos publicados equivalentes estão no portal.

## Verificações

A suíte `tests/`, as especificações `specs/`, `AGENTS.md` e as configurações `.github/` são mantidas somente localmente por decisão do proprietário. O comando pytest abaixo requer a cópia local dos testes; um clone novo não contém essa suíte nem os workflows de CI. Os resultados registrados referem-se à validação local anterior.

```bash
poetry check
poetry run pytest -q
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src
make -C docs html SPHINXOPTS="-E -a -W --keep-going"
```

A instalação/build exige rede inicialmente; a demo não precisa de GPU, cloud ou credenciais. Use apenas dados sintéticos. Não exponha o painel em rede pública sem um projeto próprio de autenticação e acesso. Não há licença de redistribuição declarada neste repositório; confirme com o autor antes de reutilizar como produto.
