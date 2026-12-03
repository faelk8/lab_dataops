API Python selecionada
======================

A referência abaixo é gerada das docstrings do código atual. O avaliador e os
contratos não exigem iniciar Spark para importação.

.. automodule:: dataops_ai.domain.contracts.events
   :members: DatasetName, DatasetContract, ContractViolation, validate_event

.. automodule:: dataops_ai.domain.quality.policy
   :members: QualityPolicy, RuleSpec, RuleSeverity, VolumeBounds, NumericRange

.. automodule:: dataops_ai.application.quality.evaluate
   :members: QualityState, QualityResult, QualityMetrics, evaluate_quality

.. automodule:: dataops_ai.application.incidents.service
   :members: persist_quality_result, annotate_incident
