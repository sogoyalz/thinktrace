"""Declarative base, shared column types and helpers for every model."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, MetaData, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, MappedColumn, mapped_column

from thinktrace_api.ids import uuid7

# Stable constraint names, so migrations can refer to them and autogenerate stays quiet.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

JsonObject = dict[str, Any]
JsonList = list[Any]


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map = {
        str: Text(),
        datetime: DateTime(timezone=True),
        date: Date(),
        uuid.UUID: UUID(as_uuid=True),
        JsonObject: JSONB(),
        JsonList: JSONB(),
    }


def uuid_pk() -> MappedColumn[Any]:
    return mapped_column(primary_key=True, default=uuid7)


def created_at() -> MappedColumn[Any]:
    return mapped_column(server_default=func.now())


def updated_at() -> MappedColumn[Any]:
    return mapped_column(server_default=func.now(), onupdate=func.now())


def one_of(column: str, values: Iterable[str], name: str | None = None) -> CheckConstraint:
    """CHECK that a text column holds one of a fixed set of values (instead of a native enum,
    so adding a value later is a one-line constraint change, not an ALTER TYPE)."""
    quoted = ", ".join("'" + value.replace("'", "''") + "'" for value in values)
    return CheckConstraint(f"{column} IN ({quoted})", name=name or column)


def rating_check(column: str = "rating") -> CheckConstraint:
    """Ratings are 0-3, or NULL meaning "not observed" (unknown is not zero)."""
    return CheckConstraint(f"{column} IS NULL OR {column} BETWEEN 0 AND 3", name=f"{column}_range")


def non_negative(*columns: str) -> list[CheckConstraint]:
    return [CheckConstraint(f"{column} >= 0", name=f"{column}_non_negative") for column in columns]
