# Ingestão incremental, replay e recuperação

`BatchLedger` calcula SHA-256 dos bytes observados e combina esse hash com o
contexto de execução. A chave de recibo incorpora versão da política, `run_id`,
dataset, quantidade esperada, relógio e identidade do destino SQLite. Assim,
conteúdo igual pode ser reavaliado quando muda o contexto temporal ou destino.

A sequência é: consultar recibo, executar efeito idempotente no destino e gravar
recibo na transação do ledger. O ledger fica em banco separado do catálogo de
incidentes. Se houver falha após o commit no destino e antes do recibo, o replay
repete o upsert sem duplicar incidente. Não existe transação distribuída.

## Limites operacionais

- Apenas um executor local por ledger é suportado.
- Alterar política exige incrementar sua versão no contexto.
- A URL SQLite identifica o destino; recriar um banco no mesmo caminho exige
  novo ledger/contexto para não pular lotes que precisam ser restaurados.
- Reutilizar recibo não representa uma nova medição de saúde.
- O MVP é batch. Kafka não acrescenta valor obrigatório para snapshots locais
  pequenos, replay por hash e relógio controlado; streaming permanece evolução.

`read_observed` lê somente o JSONL selecionado. JSON inválido vira uma observação
estrutural inválida com contexto de dataset/run, sem preservar raw payload no
catálogo de incidentes. O leitor não procura manifestos em diretórios irmãos.

Para recuperar, preserve logs e banco existentes, descubra se o commit no destino
ocorreu e repita o mesmo contexto. Se o destino foi perdido, use output-dir novo
para reconstruir do gerador. Não apague bancos ou recibos por tentativa e erro.
