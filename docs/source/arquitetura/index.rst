Arquitetura e responsabilidades
===============================

.. mermaid::

   flowchart LR
     GEN[Gerador sintético] --> OBS[JSONL observado]
     GEN --> REF[Manifesto de referência]
     OBS --> DQ[Avaliador puro]
     OBS --> B[SDP Bronze]
     B --> S[SDP Silver classificado]
     S --> Q[Quarentena]
     S --> G[Gold por execução/dataset]
     G --> DB[SQLite de qualidade]
     DQ --> DB
     DB --> UI[Dashboard e ações humanas]
     REF --> EXP[Avaliação do experimento]
     DB --> EXP

O fluxo operacional nunca consulta o manifesto. O runner do experimento lê os
rótulos após avaliar/persistir a observação para comparar a decisão com a verdade
sintética. Não há componente LLM neste caminho.

.. toctree::
   :maxdepth: 2

   camadas
   ingestao
   sdp
   persistencia
   decisoes

Estrutura do código
-------------------

``domain`` contém contratos, políticas e tipos; ``application`` concentra avaliação,
experimento e casos de uso de incidentes; ``infrastructure`` contém gerador,
SQLite, ledger e execução/leitura Spark. ``cli.py`` compõe os adaptadores.
``dashboard/app.py`` apresenta dados persistidos com Streamlit.

O SDK SDP exige definições declarativas em ``pipelines/``. Não há escrita oculta,
``collect`` amplo ou UDF de validação nessas definições; as regras Spark são
expressões DataFrame. A API pura continua testável sem iniciar Java.
