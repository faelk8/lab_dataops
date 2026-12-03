# Contratos de dados e políticas

## Envelope comum — versão 1.0

| Campo | Tipo/semântica |
| --- | --- |
| `dataset_id` | `orders`, `payments` ou `products` |
| `run_id` | identidade determinística do lote |
| `event_id` | identidade do evento; dedupe do SDP por run/dataset/event_id |
| `event_time` | instante de negócio em UTC com sufixo Z |
| `ingested_at` | instante observado de ingestão em UTC com sufixo Z |
| `schema_version` | string `1.0` |
| `synthetic` | booleano identificando a origem sintética |

Todos os campos atuais são obrigatórios e não nulos. Strings monetárias têm duas
casas decimais. Inteiros não aceitam booleanos como substitutos.

## Campos de domínio

| Dataset | Chave declarada | Campos específicos |
| --- | --- | --- |
| orders | order_id | order_id, customer_id, product_id, quantity (inteiro), unit_price, currency, status |
| payments | payment_id | payment_id, order_id, amount, currency, status |
| products | product_id | product_id, sku, category, unit_price, active (booleano) |

Campos sem tipo marcado na tabela são strings. A chave declarada descreve o
contrato, mas a deduplicação atual usa `event_id`; não suponha integridade
referencial orders/payments/products implementada no pipeline.

## Políticas

| Regra | Limiar |
| --- | --- |
| schema | null; obrigatória na política |
| volume | mínimo obrigatório e máximo opcional, inclusivos |
| freshness | duração positiva contra o relógio injetado |
| ingestion_lag | duração positiva entre event_time e ingested_at |
| null_rate:campo | fração máxima entre 0 e 1 |
| uniqueness:campo | proporção mínima entre 0 e 1 |
| range:campo | limites decimais finitos inclusivos |
| consistency:run_id | null; consistência do identificador |

Toda regra inclui severidade (`info`, `warning`, `error`, `critical`), ação e
responsável. Nome repetido, campo fora do contrato ou threshold incompatível
é erro de configuração. O loader JSON rejeita campos extras e formatos inválidos.

## Manifesto do experimento

Cada rótulo contém dataset_id, run_id, event_id, event_time, ingested_at,
schema_version, expected_incident_type e seed. Ele fica em `reference/`, separado
de `input/`. O detector não recebe `expected_incident_type`; o runner só lê a
verdade após a decisão operacional.
