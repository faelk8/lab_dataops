# Roteiro de aprendizado

## SDP versus Structured Streaming

SDP descreve um grafo de datasets e dependências; Structured Streaming executa
consultas incrementais sobre fontes de streaming. O laboratório atual usa batch
com materialized views. Um decorator de tabela não transforma uma fixture local
em fluxo Kafka ou demonstra latência por event-time.

Exercício: gere um lote normal, execute a demo, depois repita e confira recibos e
contagens. Execute `--spark` e localize os quatro datasets Parquet. Explique por
que `dry-run` não comprova materialização e por que o warehouse é isolado.

## Questões para revisão

1. Como ausência de evento pode falhar freshness sem inventar uma observação?
2. Qual a diferença entre estado da qualidade e resolução operacional?
3. O que acontece entre commit do destino e recibo do ledger?
4. Por que um TP binário não prova identificação correta da regra causadora?
5. Que medidas faltariam antes de levar o dashboard a uma rede de produção?

## Próximos estudos

Integridade referencial, políticas temporais por janela, benchmark controlado e
métricas humanas de reconhecimento/recuperação são evoluções úteis. Avaliar IA
só depois de delimitar evidência sanitizada, consentimento, prompt versionado e
testes de injection; nada disso é dependência da demo atual.
