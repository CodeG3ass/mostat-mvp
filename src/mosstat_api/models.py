from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, UniqueConstraint, CheckConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from mosstat_api.config import settings

class Base(DeclarativeBase):
    pass

class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("dataset", "period", "category", "unit", name="uq_observation"), CheckConstraint("year BETWEEN 1900 AND 2100", name="ck_year"))
    id: Mapped[int] = mapped_column(primary_key=True)
    dataset: Mapped[str] = mapped_column(String(64), index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)
    year: Mapped[int] = mapped_column(Integer, index=True)
    category: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str] = mapped_column(String(100))
    value: Mapped[float] = mapped_column(Float)
    source_url: Mapped[str] = mapped_column(String(2000))
    source_sha256: Mapped[str] = mapped_column(String(64))
    source_cell: Mapped[str] = mapped_column(String(200))

class ImportRun(Base):
    __tablename__ = "import_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    dataset: Mapped[str] = mapped_column(String(64), index=True)
    sha256: Mapped[str] = mapped_column(String(64))
    rows: Mapped[int] = mapped_column(Integer)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)

def get_session():
    with SessionLocal() as session:
        yield session
