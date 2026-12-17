import os
os.environ["DATABASE_URL"] = "sqlite://"
from pathlib import Path
from tempfile import TemporaryDirectory
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from mosstat_api.main import app
from mosstat_api.models import Base, Observation, get_session
from mosstat_api.service import import_file

@pytest.fixture
def context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        def dependency():
            yield session
        app.dependency_overrides[get_session] = dependency
        with TestClient(app) as client, TemporaryDirectory() as directory:
            path = Path(directory)/"test.csv"
            path.write_text("period,category,unit,value\n2024,Тест,%,12.5\n2023,Тест,%,10\n", encoding="utf-8")
            yield client, session, path
    app.dependency_overrides.clear()
    engine.dispose()

def test_import_api_sql_agree(context):
    client, session, path = context
    first = import_file(session, path, "poverty_rate")
    second = import_file(session, path, "poverty_rate")
    assert first["inserted"] == 2 and second["inserted"] == 0
    assert session.scalar(select(func.count()).select_from(Observation)) == 2
    response = client.get('/api/observations', params={"dataset":"poverty_rate", "year":2024})
    assert response.status_code == 200
    assert response.json()["items"][0]["value"] == session.scalar(select(Observation.value).where(Observation.year == 2024)) == 12.5
    assert client.get('/api/observations?dataset=poverty_rate&limit=1&offset=1').json()['items'][0]['period'] == '2024'
    assert '12.5' in client.get('/api/export.csv?dataset=poverty_rate').text

def test_validation(context):
    client, _, _ = context
    assert client.get('/health').json() == {"status":"ok"}
    assert client.get('/ready').status_code == 200
    assert client.get('/api/observations?dataset=unknown').status_code == 404
    for query in ('year=1800','limit=0','offset=-1','period=2024-13'):
        assert client.get('/api/observations?dataset=poverty_rate&'+query).status_code == 422
    assert client.get('/api/observations?dataset=poverty_rate').json()['items'] == []
