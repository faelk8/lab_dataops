# Testes e verificações

A pasta `tests/` e os workflows `.github/` ficam somente locais, conforme as regras de ignore do proprietário. Um clone novo não inclui a suíte nem CI remoto; execute pytest apenas na instalação que preserva os testes locais.

```bash
poetry check
poetry run pytest -q
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src
make -C docs html SPHINXOPTS="-E -a -W --keep-going"
```

A validação registrada do código em VAL-001 foi 78 testes aprovados e seis
integrações Spark condicionais puladas. Ruff, formatação e mypy passaram. Os seis
checks legados dependem de warehouses temporários selecionados por variáveis
`DATAOPS_AI_*_OUTPUT`; não interpretá-los como executados na suíte padrão.
O E2E Spark real foi executado separadamente local e em contêiner e consultou
Parquet e SQLite após o run.

## Cobertura relevante

- seed/reprodutibilidade e separação de manifesto;
- contrato válido/inválido, UTC e campos extras;
- regras, unknown e freshness sem eventos com relógio controlado;
- persistência, reabertura SQLite, ações humanas e evidência preservada;
- sanitização, whitelist de métricas Gold e filtros por run/dataset;
- replay incremental, interrupção após efeito e antes de recibo;
- destino novo com output-dir compartilhado;
- importação Gold com múltiplos part files e rejeição de grupos duplicados.

A compilação do portal e os comandos de exemplo são verificados na tarefa
DOC-002. Não há teste visual automatizado do tema ou prova de renderização de
Mermaid em todos os navegadores. Não crie dados fictícios de cobertura percentual.
