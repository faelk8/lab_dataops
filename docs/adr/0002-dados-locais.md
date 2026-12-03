# ADR 0002 — Dados somente locais e ignorados

Status: implementado. Issue: #11; evidências anteriores #7 e #9 quando aplicáveis.

## Contexto

Fixtures, bancos e Parquet são reconstruíveis e não devem ser enviados ao GitHub.

## Decisão

Gerar fontes pela CLI; retirar data/ do índice preservando bytes locais e todas as regras de ignore.

## Alternativas

Versionar fixtures facilitaria primeiro run, mas contraria a política explícita de Rafael.

## Consequências

Checkout novo precisa executar geração/demo antes do SDP isolado; histórico anterior não é reescrito.

## Validação

Raiz confere git ls-files data, hashes locais e árvore remota na tarefa #11.
