from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import EmploymentStatus, sql_in
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.asset import Asset


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("employee_id", name="uq_employees_employee_id"),
        UniqueConstraint("email", name="uq_employees_email"),
        CheckConstraint(f"employment_status IN ({sql_in(EmploymentStatus)})", name="ck_employees_status"),
        CheckConstraint("email = LOWER(email)", name="ck_employees_email_lower"),
        Index("ix_employees_department", "department"),
        Index("ix_employees_status", "employment_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[str] = mapped_column(String(30), nullable=False)
    employee_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[str] = mapped_column(String(80), nullable=False)
    employment_status: Mapped[str] = mapped_column(String(10), nullable=False, default=EmploymentStatus.ACTIVE.value)

    assets: Mapped[list["Asset"]] = relationship(back_populates="assigned_employee")

    @property
    def is_active(self) -> bool:
        return self.employment_status == EmploymentStatus.ACTIVE
