"""Contratos versionados e validação das entradas de eventos do MVP."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class DatasetName(StrEnum):
    """Identificadores estáveis dos domínios fictícios."""

    ORDERS = "orders"
    PAYMENTS = "payments"
    PRODUCTS = "products"


@dataclass(frozen=True, slots=True)
class DatasetContract:
    """Descreve os campos requeridos e tipos da versão de um dataset.

    Attributes:
        dataset_id: Identificador usado nos eventos e no manifesto.
        schema_version: Versão semântica do contrato.
        fields: Tipos JSON esperados para cada campo do evento.
        nullable_fields: Campos que aceitam valor nulo.
        primary_key: Chave de negócio única no domínio.
        description: Semântica resumida do dataset.
    """

    dataset_id: DatasetName
    schema_version: str
    fields: Mapping[str, str]
    nullable_fields: tuple[str, ...]
    primary_key: str
    description: str


@dataclass(frozen=True, slots=True)
class ContractViolation:
    """Representa uma divergência observável em um evento.

    Attributes:
        field: Campo inválido ou ausente.
        rule: Regra do contrato que falhou.
        expected: Tipo ou formato esperado.
        actual: Descrição do valor observado.
    """

    field: str
    rule: str
    expected: str
    actual: str


_COMMON_FIELDS: dict[str, str] = {
    "dataset_id": "string",
    "run_id": "string",
    "event_id": "string",
    "event_time": "utc_datetime",
    "ingested_at": "utc_datetime",
    "schema_version": "string",
    "synthetic": "boolean",
}

CONTRACTS: dict[DatasetName, DatasetContract] = {
    DatasetName.ORDERS: DatasetContract(
        dataset_id=DatasetName.ORDERS,
        schema_version="1.0",
        fields={
            **_COMMON_FIELDS,
            "order_id": "string",
            "customer_id": "string",
            "product_id": "string",
            "quantity": "integer",
            "unit_price": "decimal_string",
            "currency": "string",
            "status": "string",
        },
        nullable_fields=(),
        primary_key="order_id",
        description="Uma linha representa um pedido fictício de um produto.",
    ),
    DatasetName.PAYMENTS: DatasetContract(
        dataset_id=DatasetName.PAYMENTS,
        schema_version="1.0",
        fields={
            **_COMMON_FIELDS,
            "payment_id": "string",
            "order_id": "string",
            "amount": "decimal_string",
            "currency": "string",
            "status": "string",
        },
        nullable_fields=(),
        primary_key="payment_id",
        description="Uma linha representa uma tentativa de pagamento fictícia.",
    ),
    DatasetName.PRODUCTS: DatasetContract(
        dataset_id=DatasetName.PRODUCTS,
        schema_version="1.0",
        fields={
            **_COMMON_FIELDS,
            "product_id": "string",
            "sku": "string",
            "category": "string",
            "unit_price": "decimal_string",
            "active": "boolean",
        },
        nullable_fields=(),
        primary_key="product_id",
        description="Uma linha representa um produto fictício do catálogo.",
    ),
}


def validate_event(
    event: Mapping[str, object], contract: DatasetContract
) -> tuple[ContractViolation, ...]:
    """Valida presença, nulabilidade e tipo JSON dos campos de um evento.

    Args:
        event: Evento serializável observado.
        contract: Contrato de domínio aplicável.

    Returns:
        Violações encontradas, na ordem estável do contrato.
    """
    violations: list[ContractViolation] = []
    for field, expected_type in contract.fields.items():
        if field not in event:
            violations.append(ContractViolation(field, "required", expected_type, "missing"))
            continue

        value = event[field]
        if value is None:
            if field not in contract.nullable_fields:
                violations.append(ContractViolation(field, "not_null", expected_type, "null"))
            continue

        valid = _matches_type(value, expected_type)
        if not valid:
            violations.append(ContractViolation(field, "type", expected_type, type(value).__name__))

    for field in sorted(event.keys() - contract.fields.keys()):
        violations.append(ContractViolation(field, "additional", "no undeclared field", "present"))

    schema_version = event.get("schema_version")
    if schema_version != contract.schema_version:
        violations.append(
            ContractViolation(
                "schema_version", "version", contract.schema_version, str(schema_version)
            )
        )

    if event.get("dataset_id") != contract.dataset_id.value:
        violations.append(
            ContractViolation(
                "dataset_id", "domain", contract.dataset_id.value, str(event.get("dataset_id"))
            )
        )
    return tuple(violations)


def _matches_type(value: object, expected_type: str) -> bool:
    """Compara um valor JSON com o nome de tipo registrado no contrato."""
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "decimal_string":
        if not isinstance(value, str):
            return False
        whole, separator, fraction = value.partition(".")
        return bool(whole.isdigit() and separator and len(fraction) == 2 and fraction.isdigit())
    if expected_type == "utc_datetime":
        if not isinstance(value, str) or not value.endswith("Z"):
            return False
        try:
            parsed = datetime.fromisoformat(value[:-1] + "+00:00")
        except ValueError:
            return False
        return parsed.tzinfo is not None and parsed.utcoffset() == UTC.utcoffset(parsed)
    return False
