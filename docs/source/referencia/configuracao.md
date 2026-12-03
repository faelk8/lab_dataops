# Configuração e versões

| Opção | Uso |
| --- | --- |
| DATAOPS_AI_DB_PATH | caminho SQLite do processo; default data/incidents.sqlite3 |
| DATAOPS_AI_INPUT_PATH | JSONL observado para SDP; preferir caminho absoluto |
| DATAOPS_AI_MAX_INGESTION_LAG_SECONDS | inteiro positivo opcional, atraso máximo no SDP |
| DATAOPS_UID / DATAOPS_GID | UID/GID do usuário no build e runtime Compose |
| SPARK_LOCAL_IP | 127.0.0.1 no helper local para comunicação interna |

`--database` seleciona explicitamente o banco da CLI e é transmitido ao processo
do painel. O helper Spark usa warehouse isolado e log por execução.

## Dependências e compatibilidade

Python do aplicativo: 3.12; PySpark: 4.2.0 (`pipelines`); Java: 17+.
SQLAlchemy, Alembic e Streamlit estão no lockfile Poetry. A imagem fixa
Python 3.12.12 slim Bookworm e OpenJDK 17. Os requisitos de Sphinx ficam em
`docs/requirements.txt` e separados do runtime do aplicativo.

## Limites de recurso

O Compose reserva limites de 2 CPUs e 4 GiB de RAM, e tmpfs /tmp de 1 GiB.
Não são resultados de dimensionamento para produção. Parquet e SQLite são
arquivos locais; acompanhe tamanho do diretório e retenha somente execuções úteis.
Não há medidor de custo financeiro, SLO ou cálculo de MTTA/MTTR implementado.
