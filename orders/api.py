"""HTTP API of the orders service."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import Connection, Engine

from orders import service

router = APIRouter()


class NewOrder(BaseModel):
    customer_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    currency: str = Field(default="EUR", min_length=3, max_length=3)
    id: str | None = None


def get_conn(request: Request) -> Iterator[Connection]:
    """One transaction per request."""
    with request.app.state.engine.begin() as conn:
        yield conn


@router.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@router.post("/orders", status_code=201)
def create(body: NewOrder, conn: Connection = Depends(get_conn)) -> service.Order:
    return service.create_order(
        conn, customer_id=body.customer_id, amount_cents=body.amount_cents, currency=body.currency, order_id=body.id
    )


@router.get("/orders/{order_id}")
def read(order_id: str, conn: Connection = Depends(get_conn)) -> service.Order:
    try:
        return service.get_order(conn, order_id)
    except service.OrderNotFound:
        raise HTTPException(status_code=404, detail="order not found") from None


@router.post("/orders/{order_id}/pay")
def pay(order_id: str, conn: Connection = Depends(get_conn)) -> service.Order:
    try:
        return service.mark_paid(conn, order_id)
    except service.OrderNotFound:
        raise HTTPException(status_code=404, detail="order not found") from None
    except service.InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


@router.post("/orders/{order_id}/refund")
def refund(order_id: str, conn: Connection = Depends(get_conn)) -> service.Order:
    try:
        return service.refund_order(conn, order_id)
    except service.OrderNotFound:
        raise HTTPException(status_code=404, detail="order not found") from None
    except service.InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


def create_app(engine: Engine) -> FastAPI:
    app = FastAPI(title="orders")
    app.state.engine = engine
    app.include_router(router)
    return app
