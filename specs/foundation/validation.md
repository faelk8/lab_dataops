# Estratégia de validação

## Pirâmide de testes

- Domínio: estados, contratos, ausência de medição e severidade em testes puros.
- Aplicação: relógio controlado, replay/idempotência, separação dos rótulos e repositórios substitutos.
- Dados: pelo menos seis cenários com seed; matriz TP/FP/FN/TN comparada ao manifesto separado.
- Spark/SDP: `dry-run` e `run` em fixtures temporárias; consultar Gold, schema, quarentena e replay.
- Integração: SQLAlchemy/SQLite e Parquet isolados por execução.
- Interface: leitura das métricas sem conexão externa.
- Arquitetura: detector não carrega verdade esperada; domínio não importa Spark, armazenamento ou UI.
- E2E: geração -> Bronze/Silver/Gold -> detector -> incidentes -> dashboard.

## Gatilhos de aceite

- Cenário limpo não deve alertar; se houver falsos alertas, reportar.
- Freshness é avaliada com relógio UTC simulado e ausência de eventos.
- Pelo menos seis falhas reproduzíveis com labels ocultos ao detector.
- Reprocessar o mesmo `run_id` não duplica métricas ou incidentes.
- SDP `dry-run` é seguido por `run` e consulta dos artefatos persistidos; dry-run sozinho não comprova dados.
- Matriz de confusão e postmortem usam somente resultados observados.

## Evidência de ambiente

Nesta fase foram executados `git status`, leitura de versões locais, `spark-pipelines --help`, `docker info` e consulta à documentação oficial Spark. A CLI falhou por falta de `grpcio-status`; daemon Docker responde. Nenhum teste de aplicação existe ainda. Comandos oficiais serão registrados após definir dependências.

## Gates da fase fundamental

- Requisitos têm critérios observáveis e estão registrados.
- Tecnologias, versões e alternativas distinguem observação de proposta.
- Atividades têm IDs, Issues, dependências e gates.
- Arquitetura, operação, dados e recursos estão descritos.
- Dependências não comprovadas constam como pendência, sem decisão inventada.
- Código permanece bloqueado até `PLAN-001` validada localmente e commits planejados publicados na branch da Issue #1.
- README/documentação final e atualização editorial ocorrem depois do código e testes, conforme pedido.
