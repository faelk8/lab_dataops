# Instalação local e documentação

## Preparar o checkout

```bash
cd /home/rafael/Documentos/github/lab_dataops
poetry env use python3.12
poetry sync
poetry run dataops-ai --version
poetry run dataops-ai --help
```

A versão do pacote é 0.1.0. O lockfile fixa a instalação reproduzível. O código
foi validado com Python 3.12 e PySpark 4.2.0; o host usou Java 21 e a imagem usa
OpenJDK 17. Execute a CLI na raiz para localizar a configuração Alembic.

`data/` não vem do GitHub. O comando `experiment` cria diretórios, banco e
fixtures necessários. A CLI `generate` cria somente arquivos; não persiste
resultados no painel. Nenhuma credencial é necessária para a demo.

## Compilar o portal

O Makefile prefere o Python Anaconda base existente e aceita `PYTHON` explícito.
Não confunda o ambiente do aplicativo com o ambiente de documentação.

```bash
python -m pip install -r docs/requirements.txt
make -C docs html SPHINXOPTS="-E -a -W --keep-going"
python -m http.server 8000 --bind 127.0.0.1 --directory docs/build/html
```

Abra <http://127.0.0.1:8000>. Para escolher outro Python, use
`make -C docs html PYTHON=/caminho/python`. Para recompilar durante edição:

```bash
make -C docs live
```

O comando `live` usa `sphinx-autobuild`; a URL efetiva aparece no terminal.
A compilação HTML com `-W` verifica referências Sphinx e transforma warnings
em falhas. A renderização Mermaid exige JavaScript no navegador; a compilação
HTML não prova o desenho visual de cada diagrama.
