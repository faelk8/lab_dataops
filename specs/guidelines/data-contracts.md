# Contratos e qualidade de dados

Todo conjunto de dados, tópico ou tabela compartilhada possui contrato versionado com responsável, granularidade, chave, campos,
tipos, nulabilidade, semântica, classificação, compatibilidade e política de evolução.

## Alterações

- Mudança incompatível é tarefa executada isoladamente (`runs_alone`), tem migração e reabre consumidores afetados.
- Produtor e consumidores validam o mesmo contrato; não duplicam esquemas manualmente.
- Dados inválidos têm comportamento explícito: rejeição, quarentena ou correção rastreável.
- Reprocessamentos históricos são idempotentes e não misturam versões silenciosamente.

## Qualidade mínima

Cada regra pertence ao contrato de dataset e declara limite, responsável, severidade, ação e evidência. O MVP cobre completude, unicidade, validade, consistência, atualidade e volume. Limiares são configuráveis por dataset; não há valores universais nesta fase. Uma medição ausente retorna `unknown` e indica a evidência faltante. Reconciliações usam contagens por `run_id`, chaves de evento e contagem de rejeições/quarentena. Labels esperados vivem em manifesto separado e nunca são acessíveis ao detector.
