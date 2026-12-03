# Contratos e avaliação pura

Os três domínios são pedidos (`orders`), pagamentos (`payments`) e produtos
(`products`). A versão atual do contrato é `1.0`. Veja a [referência de
contratos](../referencia/contratos.md) para os campos.

`validate_event` verifica campos presentes, nulabilidade, tipos, campos extras,
versão e identidade do dataset. Datas precisam ser UTC com `Z`; números monetários
usam strings decimais com duas casas. Isso evita usar float como contrato de dinheiro.

`evaluate_quality` recebe eventos, `QualityPolicy`, instante de avaliação e
`run_id` explícito quando o lote estiver vazio. Não abre arquivos, banco ou manifesto.
A política exige regra `schema` e permite volume, freshness, atraso, nulidade,
unicidade, faixa e consistência de `run_id`. Os limites pertencem ao dataset e
experimento, não a constantes universais de saúde.

O resultado contém contagens observadas, violações com regra/severidade/ação/owner,
evidências sanitizadas e motivos de desconhecimento. Erro técnico de argumentos
é `QualityEvaluationError`; não é convertido silenciosamente em dados saudáveis.

## Estado da qualidade

| Estado | Interpretação |
| --- | --- |
| `healthy` | sem erro/alerta ou insuficiência de medição; regras info não degradam o estado |
| `degraded` | violação warning sem error/critical |
| `failed` | violação de regra error/critical |
| `unknown` | medição insuficiente e nenhuma violação prevalecente |

A ausência de lote, sozinha, não comprova sucesso. Uma política com volume mínimo
e freshness pode produzir falha em lote vazio; sem evidência suficiente para
outras regras, registra motivos unknown. O relógio é injetado para testar ausência
e UTC sem esperar tempo real.

## Paridade com Spark

O SDP reutiliza `CONTRACTS` para schema/presença e aplica regras distribuídas.
Ele não executa o avaliador Python linha a linha e não implementa todas as regras
de `QualityPolicy`. O avaliador estrito rejeita campos extras; a leitura Spark
usa schema superset e pode ignorar adições. Não afirme equivalência completa entre
as duas avaliações: a referência do experimento binário é a API determinística.
