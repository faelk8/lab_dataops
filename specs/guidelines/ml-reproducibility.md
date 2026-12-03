# Reprodutibilidade de ciência de dados e ML

## Experimentos

Cada experimento registra hipótese, versão do código e conjunto de dados, filtros, atributos, semente aleatória,
divisões, ambiente, linha de base, métricas, parâmetros e localização dos artefatos. Métrica sem linha de base ou sem conjunto de avaliação
preservado não sustenta promoção.

## Validade

- As divisões respeitam tempo, grupos e unidade observacional quando aplicável.
- Vazamento de dados é analisado e testado explicitamente.
- Comparações usam protocolo idêntico e informam incerteza quando relevante.
- Subgrupos críticos, viés, robustez e falhas conhecidas são documentados.
- `model-validation` é independente da implementação e define recomendação de promoção.

## Produção

Notebook exploratório não é artefato de produção. A promoção extrai regras para módulos testáveis, garante
paridade entre treino e inferência, registra modelo e dados, define reversão e monitora qualidade, desvio,
latência e custo.

Não há componente ML no MVP e nenhuma ferramenta de rastreamento/registro de modelos foi selecionada. Se a camada de resumo assistido for aprovada depois do baseline determinístico, toda entrada será sanitizada, prompt versionado, saída rotulada como hipótese e teste de prompt injection será obrigatório. Não habilitar chamadas externas por padrão.
