# Execução Docker

## Build e processamento offline

O Dockerfile instala dependências e copia código, migrações e fontes SDP. O
processo executa como usuário `dataops`, com UID/GID parametrizados no build.
O Compose limita CPU/memória e mantém a raiz em leitura. O diretório `data` é
um bind local gravável; nenhum conteúdo de dados é incorporado à imagem.

```bash
export DATAOPS_UID=$(id -u)
export DATAOPS_GID=$(id -g)
docker compose build app
docker compose run --rm app experiment --output-dir /workspace/data/demo-docker --database /workspace/data/demo-docker.sqlite3 --spark
```

Use os mesmos UID/GID no build e na execução. O cadastro do usuário é necessário
para o login Hadoop; somente sobrescrever o UID do processo pode falhar. O build
precisa internet; a demo usa `network_mode: none` e funciona sem acesso externo.

O Compose configura `HOME=/tmp` e `JAVA_TOOL_OPTIONS` com `user.home=/tmp` para
os caches Java/Ivy no filesystem de leitura. `/tmp` é tmpfs de 1 GiB com execução
permitida para bibliotecas nativas Spark. Os limites são 2 CPUs e 4 GiB de memória.
O hostname local e `SPARK_USER=dataops` evitam dependência de identidade externa.

## Painel sobre o mesmo banco

Pelo ambiente local:

```bash
poetry run dataops-ai incidents dashboard --database data/demo-docker.sqlite3
```

Para usar também a interface em um contêiner, execute na raiz do checkout:

```bash
docker run --rm --init --read-only --cpus 2 --memory 4g --tmpfs /tmp:rw,nosuid,size=256m --env HOME=/tmp --mount "type=bind,src=$PWD/data,dst=/workspace/data" --publish 127.0.0.1:8501:8501 dataops-ai:local incidents dashboard --database /workspace/data/demo-docker.sqlite3 --host 0.0.0.0 --port 8501
```

Abra <http://127.0.0.1:8501>. `0.0.0.0` é o bind interno; a publicação do host
fica em loopback. O Compose de processamento não publica portas e tem rede
`none`, por isso não deve ser usado para expor o painel. Ctrl+C encerra o servidor.

## O que foi comprovado

O smoke de VAL-001 executou Spark/Gold/SQLite em imagem non-root, rede `none`,
raiz de leitura, tmpfs e bind temporário. Um contêiner novo reabriu o SQLite e
conferiu 36 snapshots, 36 incidentes e três grupos Gold; o replay pulou 33 lotes.
Não houve medição de tempo total do build nem benchmark comparativo.
