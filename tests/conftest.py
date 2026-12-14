import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from orders.api import create_app
from orders.db import migrate


@pytest.fixture
def engine(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'orders.db'}")
    migrate(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    with TestClient(create_app(engine)) as client:
        yield client
