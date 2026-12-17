import csv
import io
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from mosstat_api.models import Observation, get_session
from mosstat_api.sources import SOURCES, SOURCES_BY_CODE

from mosstat_api.config import settings


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1 FROM observations LIMIT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable or migrations not applied")
    return {"status": "ok"}


@app.get("/api/datasets")
def datasets(session: Session = Depends(get_session)):
    result = []
    for source in SOURCES:
        count = session.scalar(select(func.count()).select_from(Observation).where(Observation.dataset == source.code))
        result.append({"code": source.code, "name": source.name, "source_url": source.page_url, "count": count})
    return result


def check_dataset(code):
    if code not in SOURCES_BY_CODE:
        raise HTTPException(404, "Dataset not found")


@app.get("/api/datasets/{code}/filters")
def filters(code: str, session: Session = Depends(get_session)):
    check_dataset(code)
    result = {}
    for name in ("year", "category", "unit"):
        column = getattr(Observation, name)
        result[{"year": "years", "category": "categories", "unit": "units"}[name]] = list(session.scalars(select(column).where(Observation.dataset == code).distinct().order_by(column)))
    return result


def filtered(code, year, category, unit, period):
    check_dataset(code)
    query = select(Observation).where(Observation.dataset == code)
    for name, value in (("year", year), ("category", category), ("unit", unit), ("period", period)):
        if value is not None:
            query = query.where(getattr(Observation, name) == value)
    return query


def serialize(row):
    return {name: getattr(row, name) for name in ("id", "dataset", "period", "year", "category", "unit", "value", "source_url", "source_sha256", "source_cell")}


@app.get("/api/observations")
def observations(dataset: str, year: int | None = Query(None, ge=1900, le=2100),
                 category: str | None = None, unit: str | None = None,
                 period: str | None = Query(None, pattern=r"^(19|20)\d{2}(-(0[1-9]|1[0-2]))?$"),
                 limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0),
                 session: Session = Depends(get_session)):
    query = filtered(dataset, year, category, unit, period)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    rows = session.scalars(query.order_by(Observation.period, Observation.category, Observation.unit).offset(offset).limit(limit))
    return {"items": [serialize(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@app.get("/api/export.csv")
def export(dataset: str, year: int | None = Query(None, ge=1900, le=2100), category: str | None = None, unit: str | None = None, session: Session = Depends(get_session)):
    query = filtered(dataset, year, category, unit, None)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["period", "category", "unit", "value", "source_url", "source_cell"])
    for row in session.scalars(query.order_by(Observation.period, Observation.category)):
        # Prevent spreadsheet formula evaluation in text cells.
        cells = [row.period, row.category, row.unit, row.value, row.source_url, row.source_cell]
        writer.writerow(["'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v for v in cells])
    return Response("\ufeff" + output.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="observations.csv"'})


if (settings.static_dir / "assets").exists():
    app.mount("/assets", StaticFiles(directory=settings.static_dir / "assets"), name="assets")

@app.get("/", include_in_schema=False)
def frontend():
    index = settings.static_dir / "index.html"
    if not index.exists():
        raise HTTPException(503, "Frontend not built. Use Docker Compose or npm run build in frontend.")
    return FileResponse(index)
