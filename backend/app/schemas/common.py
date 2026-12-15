"""Reusable field types for request/response schemas."""

from decimal import Decimal
from typing import Annotated, Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints, model_validator


def _str(max_length: int) -> Any:
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


Name30 = _str(30)
Name80 = _str(80)
Name120 = _str(120)
Name150 = _str(150)
Name100 = _str(100)

# Inputs: exact decimals, positive, max 12 digits / 2 decimal places (matches NUMERIC(12,2)).
PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]

# Outputs: money is computed with Decimal, then emitted as a JSON number with 2 dp.
Money = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float, when_used="json")]


class StrictModel(BaseModel):
    """Rejects unknown fields so typos in requests surface as validation errors."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, use_enum_values=True)


class PatchModel(StrictModel):
    """Base for PATCH bodies: every field is optional, but an explicit null is rejected
    for columns that are NOT NULL in the database."""

    NULLABLE_FIELDS: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def _reject_nulls(self) -> "PatchModel":
        for name in self.model_fields_set:
            if getattr(self, name) is None and name not in self.NULLABLE_FIELDS:
                raise ValueError(f"'{name}' cannot be null")
        if not self.model_fields_set:
            raise ValueError("Request body must contain at least one field to update")
        return self
