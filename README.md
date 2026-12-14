# xr-orders

The orders service of the `xr` two-repo fixture. It is small on purpose: one table, five routes.

- Owns the `orders` table in the shared Postgres database (`orders/migrations/`).
- Is the only writer of `orders.status`: `pending`, then `paid` when payment is captured, then `refunded`
  (`orders/service.py`).
- Serves the HTTP API (`orders/api.py`):

| Route | What it does |
|---|---|
| `POST /orders` | create a pending order |
| `GET /orders/{order_id}` | read an order |
| `POST /orders/{order_id}/pay` | mark it paid |
| `POST /orders/{order_id}/refund` | refund a paid order |
| `GET /healthz` | liveness |

Its consumer is [`xr-billing`](https://github.com/RubberDuck-com/xr-billing). Billing reads `orders.status` straight
from the database and calls the refund route. Nothing in this repository refers to billing. That is the point of the
fixture: a change here can break billing while this repository's own tests stay green.

## Run the tests

Python 3.12. The tests use SQLite, so no database server is needed.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e . -r requirements-test.txt
pytest -q
```

## Run the service

```sh
DATABASE_URL=postgresql+psycopg://xr@localhost:5432/xr uvicorn orders.asgi:app --port 8000
```

On startup it applies its migrations. The full stack (Postgres, orders and billing) is in xr-billing's
`docker-compose.yml`, which builds this repository at a chosen commit (`ORDERS_REF`).
