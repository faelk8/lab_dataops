# Arquitetura de software e dados

## Regra de dependência

Código produtivo segue Clean Architecture de forma proporcional ao risco:

```text
infraestrutura/adaptadores -> aplicação/casos_de_uso -> domínio
```

- Domínio não importa Spark, Kafka, Airflow, dbt, banco, armazenamento ou SDK de nuvem.
- Aplicação define portas pequenas para capacidades externas e não conhece implementações.
- Adaptadores traduzem contratos externos para os tipos internos.
- O ponto de composição é o único local que seleciona implementações concretas.
- Notebooks não são dependência de código produtivo.

Exceções exigem uma decisão em `specs/architecture/decisions.md` com benefício, custo e impacto nos testes.

## SOLID

- Separe ingestão, regra, transformação, persistência e telemetria.
- Crie abstração somente quando houver variação, fronteira externa ou necessidade real de teste.
- Portas preservam semântica e garantias entre implementações.
- Não use interfaces genéricas gigantes nem replique contratos canônicos.

## Verificação estrutural

Ferramenta planejada: import-linter quando a estrutura de pacotes estiver criada. Aplicar contratos para impedir `domain` e `application` de importar `adapters`, `infrastructure`, PySpark, SQLAlchemy e Streamlit. Confirmar sintaxe do contrato com a versão fixada da ferramenta na Issue de implementação.

```bash
poetry run lint-imports
```

## Recursos compartilhados

Registre no backlog recursos externos como caminhos virtuais: `topic:<nome>`, `table:<nome>`, `schema:<nome>`,
`bucket:<nome>`, `catalog:<nome>`, `dag:<nome>`, `model:<nome>`, `feature-view:<nome>`, `cluster:<nome>` e
`db:<nome>`.
