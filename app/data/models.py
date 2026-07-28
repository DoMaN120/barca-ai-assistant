"""
Definicja tabeli `matches` przez ORM SQLAlchemy.

Jedna tabela na start wystarczy - trzymamy surowy wynik meczu,
zamiast rozbijać na wiele powiązanych tabel (over-engineering na tym etapie).
"""
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # ID meczu z football-data.org
    competition: Mapped[str] = mapped_column(String(100))
    matchday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    utc_date: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20))  # FINISHED, SCHEDULED, itd.

    home_team: Mapped[str] = mapped_column(String(100))
    away_team: Mapped[str] = mapped_column(String(100))
    home_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    away_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Czy Barca grała u siebie - ułatwia późniejsze zapytania ("jak Barca gra u siebie?")
    barca_is_home: Mapped[bool] = mapped_column(default=True)

    def __repr__(self) -> str:
        return f"<Match {self.home_team} {self.home_score}-{self.away_score} {self.away_team}>"
