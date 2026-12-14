"""Order lifecycle: pending -> settled -> refunded. The only code that writes orders.status."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Connection, DateTime, text


class OrderNotFound(LookupError):
    """No order has this id."""


class InvalidTransition(ValueError):
    """The order is not in a state that allows this change."""


@dataclass(frozen=True)
class Order:
    id: str
    customer_id: str
    amount_cents: int
    currency: str
    status: str
    created_at: datetime
    paid_at: datetime | None
    refunded_at: datetime | None


_SELECT_ORDER = text(
    "SELECT id, customer_id, amount_cents, currency, status, created_at, paid_at, refunded_at"
    " FROM orders WHERE id = :id"
).columns(created_at=DateTime, paid_at=DateTime, refunded_at=DateTime)


def create_order(
    conn: Connection, *, customer_id: str, amount_cents: int, currency: str = "EUR", order_id: str | None = None
) -> Order:
    """Create a pending order. order_id lets a client make the call idempotent."""
    if amount_cents <= 0:
        raise ValueError("amount_cents must be positive")
    order_id = order_id or f"ord_{uuid.uuid4().hex[:16]}"
    conn.execute(
        text(
            "INSERT INTO orders (id, customer_id, amount_cents, currency)"
            " VALUES (:id, :customer_id, :amount_cents, :currency)"
        ),
        {"id": order_id, "customer_id": customer_id, "amount_cents": amount_cents, "currency": currency},
    )
    return get_order(conn, order_id)


def get_order(conn: Connection, order_id: str) -> Order:
    row = conn.execute(_SELECT_ORDER, {"id": order_id}).mappings().first()
    if row is None:
        raise OrderNotFound(order_id)
    return Order(**row)


def mark_paid(conn: Connection, order_id: str) -> Order:
    """Record that payment for a pending order was captured."""
    result = conn.execute(
        text("UPDATE orders SET status = 'settled', paid_at = CURRENT_TIMESTAMP WHERE id = :id AND status = 'pending'"),
        {"id": order_id},
    )
    if result.rowcount == 0:
        raise InvalidTransition(f"order {order_id} is {get_order(conn, order_id).status}, not pending")
    return get_order(conn, order_id)


def refund_order(conn: Connection, order_id: str) -> Order:
    """Refund a settled order in full."""
    result = conn.execute(
        text(
            "UPDATE orders SET status = 'refunded', refunded_at = CURRENT_TIMESTAMP WHERE id = :id AND status = 'settled'"
        ),
        {"id": order_id},
    )
    if result.rowcount == 0:
        raise InvalidTransition(f"order {order_id} is {get_order(conn, order_id).status}, not settled")
    return get_order(conn, order_id)
