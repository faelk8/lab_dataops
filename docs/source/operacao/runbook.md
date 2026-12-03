# Runbook de um incidente de qualidade

## Sintoma: pedido com contrato inválido

No painel, filtre `orders` e selecione o incidente de `schema` de um cenário
`nulls_out_of_contract`. Confira run_id, regra, observado/esperado e a evidência
sanitizada. O gerador usa dados sintéticos; uma impressão digital de evidência não
é o payload completo nem uma causa raiz comprovada.

1. Confirme o banco selecionado e o relógio do experimento.
2. Registre `acknowledge` e uma nota com a hipótese a investigar.
3. Consulte a contagem de inválidos e compare o schema do contrato 1.0.
4. Reproduza a injeção com a mesma seed em um diretório próprio.
5. Gere um lote normal independente e avalie com a mesma política.
6. Registre resolução operacional com evidência da correção; preserve o incidente
   original. Não marque falso positivo só porque o próximo lote ficou saudável.

## Diagnóstico por sintoma

| Sintoma | Verificação e ação |
| --- | --- |
| painel vazio | execute experiment e use o mesmo --database no painel |
| banco sem migração | experiment inicializa; ou execute incidents init |
| porta 8501 ocupada | use --port 8502; não encerre processos de terceiros |
| Spark sem fontes | execute pelo checkout ou imagem que inclui pipelines/ |
| LOCATION_ALREADY_EXISTS | use experiment --spark e warehouse isolado |
| Spark timeout/falha | preserve spark.log no sdp-* indicado; confira Java, RAM e entrada |
| erro Hadoop/Ivy em Docker | UID cadastrado no build e HOME temporário gravável |
| Permission denied no bind | confira UID/GID do dono e refaça build com argumentos corretos |
| resultado antigo após apagar DB | recibos antigos exigem novo output-dir/ledger |

## Encerramento e preservação

Ctrl+C encerra o painel. Os comandos batch terminam ao concluir. Bancos/Parquet
continuam em `data/`; não existe limpeza automática. Faça cópia dos arquivos que
deseja conservar antes de qualquer manutenção. Não exponha o painel para a rede
sem autenticação/revisão própria de segurança.
