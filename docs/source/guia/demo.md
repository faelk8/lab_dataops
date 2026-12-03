# Demo e interação

## Criar resultados

```bash
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3
```

O comando aplica a migração SQLite automaticamente e executa 11 cenários para
`orders`, `payments` e `products`: 33 unidades cenário/dataset. A seed padrão é
42, com quatro registros base e relógio simulado `2025-01-01T01:00:00Z`. Datas
antigas no painel são intencionais; não representam uma indisponibilidade atual.

## Abrir o painel

```bash
poetry run dataops-ai incidents dashboard --database data/demo.sqlite3
```

Acesse <http://127.0.0.1:8501>. Mantenha o terminal aberto e use Ctrl+C para parar.
Se a porta estiver ocupada, acrescente `--port 8502` e abra a porta correspondente.
O painel não gera novos lotes: ele consulta snapshots já persistidos.

1. Filtre execução, dataset e estado de qualidade.
2. Filtre severidade e estado operacional dos incidentes.
3. Selecione um incidente para ver a evidência e a ação sugerida.
4. Em **Registrar ação humana**, escolha `acknowledge`, `resolve` ou
   `false_positive`, informe responsável/nota e clique em salvar.
5. Confira a trilha **Auditoria de ações**.

Uma resolução operacional não modifica o resultado original nem corrige eventos.
As ações humanas são armazenadas separadamente das evidências. `unknown` permanece
consultável como snapshot mesmo quando não há incidente de regra.

## Materializar Gold com Spark

```bash
poetry run dataops-ai experiment --output-dir data/demo --database data/demo.sqlite3 --spark
```

Esse modo roda o experimento determinístico e **um lote normal adicional** no
Spark real; não materializa todos os 33 cenários no Spark. O lote adicional gera
Bronze, Silver, quarentena e Gold, cujas métricas entram no mesmo SQLite. Consulte
**Métricas Gold observadas** no painel. Cada execução Spark recebe warehouse novo
para evitar colisão do catálogo local.

## Repetir e comparar

Repita o primeiro comando: a mesma identidade de destino/contexto pula os 33
recibos concluídos, sem acumular incidentes. Para outro experimento independente:

```bash
poetry run dataops-ai experiment --seed 43 --output-dir data/demo43 --database data/demo43.sqlite3
```

Não apague apenas o banco e reutilize o ledger antigo. Se recriar o destino no
mesmo caminho, use `output-dir` novo. Veja os detalhes em
[ingestão](../arquitetura/ingestao.md).
