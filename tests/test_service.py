import pytest

from orders import service
from orders.db import migrate


def test_create_order_is_pending(engine):
    with engine.begin() as conn:
        order = service.create_order(conn, customer_id="cus_1", amount_cents=4200, order_id="ord_1")
    assert order.status == "pending"
    assert order.paid_at is None


def test_create_order_rejects_non_positive_amount(engine):
    with engine.begin() as conn, pytest.raises(ValueError):
        service.create_order(conn, customer_id="cus_1", amount_cents=0)


def test_mark_paid_sets_status_settled(engine):
    with engine.begin() as conn:
        service.create_order(conn, customer_id="cus_1", amount_cents=4200, order_id="ord_1")
        order = service.mark_paid(conn, "ord_1")
    assert order.status == "settled"
    assert order.paid_at is not None


def test_mark_paid_twice_is_rejected(engine):
    with engine.begin() as conn:
        service.create_order(conn, customer_id="cus_1", amount_cents=4200, order_id="ord_1")
        service.mark_paid(conn, "ord_1")
        with pytest.raises(service.InvalidTransition):
            service.mark_paid(conn, "ord_1")


def test_refund_settled_order(engine):
    with engine.begin() as conn:
        service.create_order(conn, customer_id="cus_1", amount_cents=4200, order_id="ord_1")
        service.mark_paid(conn, "ord_1")
        order = service.refund_order(conn, "ord_1")
    assert order.status == "refunded"
    assert order.refunded_at is not None


def test_refund_pending_order_is_rejected(engine):
    with engine.begin() as conn:
        service.create_order(conn, customer_id="cus_1", amount_cents=4200, order_id="ord_1")
        with pytest.raises(service.InvalidTransition):
            service.refund_order(conn, "ord_1")


def test_unknown_order(engine):
    with engine.begin() as conn, pytest.raises(service.OrderNotFound):
        service.mark_paid(conn, "ord_missing")


def test_migrate_is_idempotent(engine):
    assert migrate(engine) == []


def test_migration_moves_paid_orders_to_settled(engine):
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO orders (id, customer_id, amount_cents, status) VALUES ('ord_old', 'cus_1', 100, 'paid')"
        )
        conn.exec_driver_sql("DELETE FROM orders_schema_migrations WHERE version = '002_rename_paid_to_settled.sql'")
    assert migrate(engine) == ["002_rename_paid_to_settled.sql"]
    with engine.begin() as conn:
        assert service.get_order(conn, "ord_old").status == "settled"
