import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .rules import STATUS_LABELS, can_transition
from .schemas import Order, OrderCreate, OrderPage, Stats, StatusUpdate
from .store import OrderStore


def create_app(db_path: Optional[str] = None) -> FastAPI:
    app = FastAPI(title="订单履约看板 API", version="1.0.0")
    store = OrderStore(db_path or os.environ.get("ORDERS_DB", "orders.db"))
    app.state.store = store

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health():
        return {"ok": True, "labels": STATUS_LABELS}

    @app.get("/api/orders", response_model=OrderPage)
    def list_orders(
        status: Optional[str] = None,
        q: Optional[str] = None,
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=50),
    ):
        items, total = store.list(status, q, page, page_size)
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @app.post("/api/orders", response_model=Order, status_code=201)
    def create_order(payload: OrderCreate):
        customer = payload.customer.strip()
        if not customer:
            raise HTTPException(422, "客户名称不能为空")
        return store.create(customer, payload.amount_cents)

    @app.patch("/api/orders/{order_id}/status", response_model=Order)
    def update_status(order_id: int, payload: StatusUpdate):
        order = store.get(order_id)
        if not order:
            raise HTTPException(404, "订单不存在")
        if payload.to_status == order["status"]:
            return order
        if not can_transition(order["status"], payload.to_status):
            raise HTTPException(
                409, f"不允许从 {order['status']} 流转到 {payload.to_status}"
            )
        return store.update_status(order_id, payload.to_status)

    @app.get("/api/stats", response_model=Stats)
    def stats():
        return store.stats()

    @app.get("/api/orders/{order_id}", response_model=Order)
    def get_order(order_id: int):
        order = store.get(order_id)
        if not order:
            raise HTTPException(404, "订单不存在")
        return order

    return app


app = create_app()
