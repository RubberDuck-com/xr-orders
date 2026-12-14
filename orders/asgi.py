"""ASGI entry point: uvicorn orders.asgi:app (needs DATABASE_URL)."""

from orders.api import create_app
from orders.db import engine_from_env, migrate

engine = engine_from_env()
migrate(engine)
app = create_app(engine)
