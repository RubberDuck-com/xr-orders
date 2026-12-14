"""Database access: the engine and this service's schema migrations."""

from __future__ import annotations

import os
from importlib.resources import files

from sqlalchemy import Engine, create_engine, text

MIGRATIONS = files("orders") / "migrations"
_MIGRATIONS_TABLE = "orders_schema_migrations"


def engine_from_env() -> Engine:
    """The engine for DATABASE_URL, e.g. postgresql+psycopg://xr@db:5432/xr."""
    return create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


def migrate(engine: Engine) -> list[str]:
    """Apply the pending migrations in order and return the versions applied."""
    applied: list[str] = []
    with engine.begin() as conn:
        conn.exec_driver_sql(
            f"CREATE TABLE IF NOT EXISTS {_MIGRATIONS_TABLE} ("
            " version TEXT PRIMARY KEY,"
            " applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
        done = {row[0] for row in conn.exec_driver_sql(f"SELECT version FROM {_MIGRATIONS_TABLE}")}
        scripts = sorted((p for p in MIGRATIONS.iterdir() if p.name.endswith(".sql")), key=lambda p: p.name)
        for script in scripts:
            if script.name in done:
                continue
            for statement in _statements(script.read_text(encoding="utf-8")):
                conn.exec_driver_sql(statement)
            conn.execute(text(f"INSERT INTO {_MIGRATIONS_TABLE} (version) VALUES (:version)"), {"version": script.name})
            applied.append(script.name)
    return applied


def _statements(sql: str) -> list[str]:
    """The statements of a migration script: comment lines dropped, split on ';'."""
    body = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
    return [s.strip() for s in body.split(";") if s.strip()]
