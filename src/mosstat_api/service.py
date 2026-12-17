from hashlib import sha256
from pathlib import Path
from sqlalchemy import select
from mosstat_api.models import ImportRun, Observation
from mosstat_api.parsers import parse_file

def import_file(session, path: Path, code: str, source_url: str = "local file", unit=None, category=None):
    checksum = sha256(path.read_bytes()).hexdigest()
    records = parse_file(path, code, unit, category)
    inserted = updated = 0
    for record in records:
        observation = session.scalar(select(Observation).where(
            Observation.dataset == code, Observation.period == record.period,
            Observation.category == record.category, Observation.unit == record.unit))
        if observation is None:
            observation = Observation(dataset=code, period=record.period, year=int(record.period[:4]), category=record.category, unit=record.unit)
            session.add(observation)
            inserted += 1
        else:
            updated += 1
        observation.value = record.value
        observation.source_url = source_url
        observation.source_sha256 = checksum
        observation.source_cell = record.source_cell
    session.add(ImportRun(dataset=code, sha256=checksum, rows=len(records)))
    session.commit()
    return {"dataset": code, "inserted": inserted, "updated": updated, "rows": len(records), "sha256": checksum}
