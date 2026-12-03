"""Ingestão incremental local com recibos transacionais de conteúdo observado."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from sqlalchemy import Column, MetaData, String, Table, create_engine, insert, select
from sqlalchemy.pool import NullPool


class BatchLedger:
    """Registra conclusão apenas depois do efeito idempotente no destino.

    O ledger usa banco separado do catálogo de incidentes. Uma falha entre o
    destino e o recibo permite repetir o upsert, sem perda de lote. Apenas um
    executor local por ledger é suportado.
    """

    def __init__(self, path: Path) -> None:
        """Inicializa o esquema privado de recibos, versão v1."""
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{path.resolve()}", poolclass=NullPool)
        metadata = MetaData()
        self.receipts = Table(
            "batch_receipts_v1",
            metadata,
            Column("receipt_id", String, primary_key=True),
            Column("content_sha256", String, nullable=False),
            Column("source", String, nullable=False),
            Column("completed_at", String, nullable=False),
        )
        metadata.create_all(self.engine)

    def process(
        self, path: Path, context: str, completed_at: datetime, effect: Callable[[], None]
    ) -> bool:
        """Executa lote novo; replay concluído retorna False sem acumular métricas."""
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        receipt = hashlib.sha256(f"{digest}\0{context}".encode()).hexdigest()
        with self.engine.begin() as connection:
            if connection.scalar(
                select(self.receipts.c.receipt_id).where(self.receipts.c.receipt_id == receipt)
            ):
                return False
            effect()
            connection.execute(
                insert(self.receipts).values(
                    receipt_id=receipt,
                    content_sha256=digest,
                    source=str(path.resolve()),
                    completed_at=completed_at.isoformat(),
                )
            )
        return True

    def close(self) -> None:
        """Libera a engine de recibos."""
        self.engine.dispose()


def read_observed(path: Path, dataset_id: str, run_id: str) -> list[dict[str, object]]:
    """Lê somente JSONL observado; JSON inválido vira violação estrutural.

    Não abre diretórios irmãos nem rótulos. O identificador é contexto operacional
    explícito, indispensável para arquivo vazio/corrompido.
    """
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            record = None
        if not isinstance(record, dict):
            rows.append({"dataset_id": dataset_id, "run_id": run_id})
        elif record.get("dataset_id") == dataset_id:
            rows.append(record)
        elif "dataset_id" not in record:
            rows.append({"dataset_id": dataset_id, "run_id": run_id})
    return rows
