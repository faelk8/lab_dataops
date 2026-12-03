# Postmortem sintético: campo obrigatório nulo

**Natureza:** exercício deliberado de laboratório, não incidente de produção.
**Fonte:** cenário `nulls_out_of_contract` do gerador, seed e rótulos separados.

## Impacto observado

O cenário altera eventos sintéticos para violar o contrato, por exemplo
`unit_price` obrigatório em pedidos. No teste SDP da tarefa LAKE-001, duas linhas
com esse campo nulo foram classificadas como `required`, foram para quarentena
e o grupo Gold ficou `failed`. A evidência está no relatório LAKE-001; não se
atribui impacto financeiro ou indisponibilidade de clientes.

## Linha do tempo lógica reproduzível

1. Gerador cria evento base determinístico e injeta o nulo.
2. A entrada observada é fornecida ao detector sem seu rótulo esperado.
3. O contrato encontra a ausência/nulidade; o SDP classifica e materializa quarentena.
4. Gold reconcilia zero aceitos e duas linhas quarentenadas nesse ensaio.
5. O operador pode reconhecer e resolver o incidente preservando evidências.

A sequência não tem durações de produção: os timestamps são simulados e não
há medida de MTTA/MTTR humana. A causa da corrupção é conhecida porque a falha
foi injetada; numa fonte externa seria uma hipótese até investigar o produtor.

## Correção e prevenção

A correção do exercício é gerar um lote normal novo e confirmar o contrato,
sem editar o registro histórico inválido. A prevenção demonstrável é manter
validação contratual e teste regressivo de nulidade. Um gate de deploy e uma
política organizacional do produtor ficam fora deste laboratório.

## Limitações

O teste com duas linhas não prova robustez em escala. O avaliador puro e o SDP
têm coberturas diferentes; documentar essa diferença evita inferir paridade ou
uma RCA de produção a partir de um único cenário sintético.
