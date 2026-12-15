from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, field_validator

from app.core.enums import EmploymentStatus
from app.schemas.common import Name80, Name120, PatchModel, StrictModel

EmployeeCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=30, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$"),
]


class EmployeeCreate(StrictModel):
    employee_id: EmployeeCode
    employee_name: Name120
    email: EmailStr
    department: Name80
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("employee_id")
    @classmethod
    def upper_code(cls, v: str) -> str:
        return v.upper()


class EmployeeUpdate(PatchModel):
    employee_id: EmployeeCode | None = None
    employee_name: Name120 | None = None
    email: EmailStr | None = None
    department: Name80 | None = None
    employment_status: EmploymentStatus | None = None

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str | None) -> str | None:
        return v.lower() if v else v

    @field_validator("employee_id")
    @classmethod
    def upper_code(cls, v: str | None) -> str | None:
        return v.upper() if v else v


class EmployeeBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: str
    employee_name: str
    department: str
    employment_status: EmploymentStatus


class EmployeeOut(EmployeeBrief):
    email: str
    assigned_asset_count: int = 0
    created_at: datetime
    updated_at: datetime
