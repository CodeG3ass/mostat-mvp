"""Run only against an explicitly supplied TEST_DATABASE_URL PostgreSQL instance."""
import os
import uuid
import pytest
from sqlalchemy import create_engine, text, select, func
from sqlalchemy.orm import Session
from mosstat_api.models import Base, Observation
from mosstat_api.service import import_file

@pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='TEST_DATABASE_URL not set')
def test_postgresql_idempotency(tmp_path):
    engine = create_engine(os.environ['TEST_DATABASE_URL'])
    assert engine.dialect.name == 'postgresql'
    schema = 'test_' + uuid.uuid4().hex
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA {schema}'))
    try:
        with engine.connect() as connection:
            connection.execute(text(f'SET search_path TO {schema}'))
            connection.commit()
            Base.metadata.create_all(connection)
            connection.commit()
            with Session(connection) as session:
                path = tmp_path/'sample.csv'
                path.write_text('period,category,unit,value\n2024,Test,%,10\n',encoding='utf-8')
                import_file(session,path,'poverty_rate')
                import_file(session,path,'poverty_rate')
                assert session.scalar(select(func.count()).select_from(Observation)) == 1
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))
        engine.dispose()
