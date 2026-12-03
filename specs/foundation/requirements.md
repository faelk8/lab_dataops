# Requisitos do DataOps AI

## Problema e objetivo

Um job verde informa que o processamento terminou, mas não garante que os dados chegaram no prazo, mantiveram contrato ou tenham completude e unicidade adequadas. O DataOps AI será um laboratório local para gerar lotes sintéticos, injetar falhas reproduzíveis, medir qualidade e confiabilidade, registrar incidentes com evidências e permitir inspeção por uma interface simples. O baseline é determinístico e funciona offline; IA é opcional, isolada e posterior.

## Usuários e partes interessadas

- Operador/estudante: executa cenários, compara evidências e aprende a investigar incidentes.
- Autor do laboratório: mantém regras, contratos, testes, fontes sintéticas e material de portfólio.
- Revisor: confere que resultados publicados são reproduzíveis e não inventam métricas.

Todos os dados gerados são fictícios; não há usuários externos nem envio de telemetria por padrão.

## Escopo

### Inclui

- Gerador offline com seed para pedidos, pagamentos fictícios e produtos.
- Manifesto de experimentos separado dos dados vistos pelo detector.
- Cenários normais e falhas controladas, contratos por dataset e métricas ligadas a `run_id`.
- Pipeline batch incremental Bronze/Silver/Gold em Spark Declarative Pipelines (SDP), depois de validar a CLI.
- Regras determinísticas, registro local de incidentes, dashboard local e experimentos reproduzíveis.
- Docker Compose para demonstração completa, com recursos modestos.

### Não inclui

- Serviço de produção, nuvem obrigatória, GPU, coleta de dados privados ou envio para fornecedores externos.
- Kafka no MVP; só será reconsiderado se a fase batch demonstrar valor pedagógico insuficiente.
- Funcionalidades exclusivas do Databricks apresentadas como parte do SDP open source.
- IA que altere dados, thresholds, deploys ou incidentes sem decisão humana.
- Publicação no LinkedIn ou produção.
- Documentação de projeto antes de código e testes concluídos; ela será a etapa final conforme pedido.
- Sincronização do projeto com Jota.

## Requisitos funcionais

| ID | Prioridade | Requisito | Critério de aceite |
|---|---:|---|---|
| RF-001 | P0 | Gerar fixtures sintéticas para três domínios com seed e manifesto externo ao detector. | Mesma seed e parâmetros geram artefatos determinísticos e labels não são lidos pelas regras. |
| RF-002 | P0 | Injetar cenário normal, duplicata, drift, nulos, atraso, fonte ausente, variação de volume, outlier e corrupção. | Pelo menos seis cenários com resultado esperado conhecido e verificável. |
| RF-003 | P0 | Avaliar contratos configuráveis de freshness, volume, nulos, unicidade, faixas e schema. | Limites variam por dataset; falta de medição resulta em `unknown`, nunca `healthy`. |
| RF-004 | P0 | Produzir Bronze/Silver/Gold em fluxo batch local com SDP e PySpark. | `dry-run` e execução real passam; Gold e métricas são consultáveis após execução. |
| RF-005 | P0 | Registrar incidentes idempotentes por execução/regra/chaves, com evidências e causa como hipótese. | Reprocessar `run_id` não duplica indicadores nem incidentes. |
| RF-006 | P1 | Exibir estado, evidências, volumes, freshness e incidentes em dashboard local. | Interface funciona com fixtures sem conexão externa. |
| RF-007 | P2 | Produzir resumo opcional de métricas e logs sanitizados. | Desativado por padrão; sem transmissão externa; resultado rotulado como hipótese. |

## Requisitos não funcionais

- NF-001 Offline: geração, execução, validação e dashboard funcionam com arquivos locais e sem serviços externos.
- NF-002 Reprodutibilidade: seed, relógio controlável, versão e `run_id` ligados aos resultados.
- NF-003 Privacidade: dados sintéticos; segredos não entram no repositório nem em logs.
- NF-004 Integridade: falhas e exceções são explícitas; cenário sem dados não é tratado como sucesso.
- NF-005 Custo local: GPU não é exigida; Compose alvo de 2 CPUs e até 4 GiB no caminho feliz.
- NF-006 Manutenção: Python tipado, módulos pequenos, testes unitários/contratuais, logs estruturados e UTC.
- NF-007 Segurança: dashboard só local no MVP; nenhuma ação destrutiva ou publicação automática.

## Restrições, suposições e dúvidas

### Fatos observados

- Checkout greenfield com README mínimo, prompt e `gap.md`; `main` está em `origin/main`.
- Ambiente: Python 3.12.12, PySpark 4.2.0, Java 21, Docker Compose 5.8.1, pytest, Ruff, mypy, Streamlit e PyArrow.
- `spark-pipelines --help` fora do sandbox falhou por ausência de `grpcio-status >= 1.48.1`.
- Daemon Docker responde; SDP ainda não foi executado.

### Suposições propostas

- Poetry como gerenciador e lockfile versionado, pois está instalado; dependências serão fixadas após o teste real de SDP.
- SQLite local para incidentes/configuração e Parquet para dados/indicadores; confirmar em teste de replay.
- Spark SDP batch-first; Structured Streaming/Kafka fora do MVP até surgir requisito comprovado.

### Decisões pendentes

- Validar PySpark 4.2.x, Java 21 e extra `pipelines` com dependências completas; fixar após `dry-run` e `run` com fixture.
- Confirmar armazenamento e configuração por meio de replay e consultas aos artefatos.
- Decidir se Streamlit permanece após confirmar consumo local e orçamento de memória.
- Fonte externa de benchmark fica fora do MVP; licença/compatibilidade não foram verificadas e nenhum download é necessário.
