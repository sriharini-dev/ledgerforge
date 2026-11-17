
from datetime import date
from typing import Optional
from sqlalchemy import Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Holiday(Base):

    __tablename__ = "holidays"

    holiday_date: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
        index=True,
        nullable=False,
        comment="Exact calendar date of the holiday",
    )
    holiday_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Human-readable title of the holiday",
    )
    holiday_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Gazetted",
        comment="Holiday category e.g. Gazetted, Restricted, Regional",
    )
    weekday: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Name of the day of the week, e.g. Monday",
    )
    falls_on_weekend: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="False",
        comment="Indicates whether the holiday falls on a weekend ('True'/'False')",
    )
    calendar_note: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Optional remarks or calendar note",
    )

    @property
    def is_weekend_holiday(self) -> bool:
        return str(self.falls_on_weekend).strip().lower() in ("true", "1", "yes", "y")

    @property
    def formatted_title(self) -> str:
        return f"{self.holiday_name} ({self.holiday_date.strftime('%Y-%m-%d')})"

    def __repr__(self) -> str:
        return (
            f"Holiday(date={self.holiday_date!r}, "
            f"name={self.holiday_name!r}, "
            f"type={self.holiday_type!r})"
        )

    def __str__(self) -> str:
        return self.formatted_title
