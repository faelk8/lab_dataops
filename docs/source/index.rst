DataOps AI — laboratório de confiabilidade
==========================================

Um job concluído não prova que os dados chegaram completos, válidos e no horário.
Este laboratório permite gerar falhas sintéticas, avaliar regras explícitas,
materializar métricas com Apache Spark Declarative Pipelines e investigar incidentes.
Tudo pode executar localmente, sem GPU, LLM, Kafka ou serviço de nuvem obrigatório.

.. important::

   O MVP e o experimento ponta a ponta foram validados. O projeto ainda aguarda
   revisão/integração final das branches; esta documentação não afirma merge na
   ``main``. Todos os dados de domínio são sintéticos. ``data/`` permanece local
   e é reconstruída pela CLI, sem fixtures ou bancos publicados no GitHub.

Comece em :doc:`guia/index`, acompanhe o fluxo em :doc:`arquitetura/index` e
consulte :doc:`referencia/index` para comandos, contratos e API.

.. toctree::
   :maxdepth: 2
   :caption: Estudar e executar

   guia/index
   arquitetura/index
   referencia/index
   operacao/index
   experimentos/index
   editorial/index

Como estudar
------------

1. Execute a demo sem Spark e observe estados e evidências.
2. Reconheça um incidente no painel e confira a auditoria.
3. Repita o lote e compare contagens; depois execute com ``--spark``.
4. Leia os limites da matriz antes de interpretar os resultados.
5. Altere uma política em um experimento próprio e registre novo contexto.
