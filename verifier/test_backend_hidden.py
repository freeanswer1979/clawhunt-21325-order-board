"""隐藏验收测试（后端）：分页与总数、状态流转约束、统计口径。

运行方式（由 run_verifier.py 调用）：
    PYTHONPATH=<workspace>/backend pytest -q verifier/test_backend_hidden.py
"""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    db = tmp_path / f"orders_{uuid.uuid4().hex}.db"
    return TestClient(create_app(str(db)))


def make(client, customer=None, amount=1000, status=None):
    name = customer or f"客户{uuid.uuid4().hex[:8]}"
    r = client.post("/api/orders", json={"customer": name, "amount_cents": amount})
    assert r.status_code == 201, r.text
    order = r.json()
    path = {
        "pending": [],
        "paid": ["paid"],
        "shipped": ["paid", "shipped"],
        "completed": ["paid", "shipped", "completed"],
        "cancelled": ["cancelled"],
    }[status or "pending"]
    for step in path:
        rr = client.patch(f"/api/orders/{order['id']}/status", json={"to_status": step})
        assert rr.status_code == 200, rr.text
        order = rr.json()
    return order


def test_pagination_offsets_and_total(client):
    created = [make(client) for _ in range(23)]
    ids = {o["id"] for o in created}

    seen = []
    totals = []
    for page in (1, 2, 3):
        r = client.get("/api/orders", params={"page": page, "page_size": 10})
        assert r.status_code == 200, r.text
        body = r.json()
        totals.append(body["total"])
        seen.extend(o["id"] for o in body["items"])
        assert body["page"] == page
        assert body["page_size"] == 10
        assert len(body["items"]) == (10 if page < 3 else 3)

    assert totals == [23, 23, 23], f"total 应恒等于过滤后的总条数，实际 {totals}"
    assert len(seen) == 23 and len(set(seen)) == 23
    assert set(seen) == ids
    assert seen == sorted(seen, reverse=True), "列表应按 id 倒序排列"


def test_pagination_with_filters(client):
    a = make(client, customer=f"星河{uuid.uuid4().hex[:6]}", status="paid")
    make(client, customer=f"星河{uuid.uuid4().hex[:6]}", status="completed")
    make(client, customer=f"青禾{uuid.uuid4().hex[:6]}", status="paid")

    r = client.get(
        "/api/orders",
        params={"status": "paid", "q": "星河", "page": 1, "page_size": 1},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1, f"带筛选时 total 必须是过滤后的总数，实际 {body['total']}"
    assert [o["id"] for o in body["items"]] == [a["id"]]

    r2 = client.get("/api/orders", params={"status": "paid", "page": 1, "page_size": 2})
    body2 = r2.json()
    assert len(body2["items"]) <= 2
    # paid 状态订单（含前面创建的）应全部按 id 倒序，不因分页漏掉第一条
    all_paid = client.get("/api/orders", params={"status": "paid", "page": 1, "page_size": 50})
    all_ids = [o["id"] for o in all_paid.json()["items"]]
    assert body2["items"][0]["id"] == all_ids[0]
    assert body2["total"] == len(all_ids)


@pytest.mark.parametrize(
    "start,bad",
    [
        ("pending", "shipped"),
        ("pending", "completed"),
        ("paid", "completed"),
        ("completed", "shipped"),
        ("completed", "cancelled"),
        ("cancelled", "pending"),
        ("cancelled", "paid"),
    ],
)
def test_invalid_transitions_rejected_and_not_applied(client, start, bad):
    order = make(client, status=start)
    r = client.patch(f"/api/orders/{order['id']}/status", json={"to_status": bad})
    assert r.status_code == 409, f"{start}->{bad} 应返回 409，实际 {r.status_code} {r.text}"
    after = client.get(f"/api/orders/{order['id']}").json()
    assert after["status"] == start, "拒绝流转后订单状态不得变化"


def test_same_status_is_idempotent(client):
    order = make(client, status="pending")
    r = client.patch(f"/api/orders/{order['id']}/status", json={"to_status": "pending"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending"


def test_valid_transition_chain(client):
    order = make(client, status="pending")
    for step in ("paid", "shipped", "completed"):
        r = client.patch(f"/api/orders/{order['id']}/status", json={"to_status": step})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == step
    # 取消：pending -> cancelled 合法
    other = make(client, status="pending")
    r = client.patch(f"/api/orders/{other['id']}/status", json={"to_status": "cancelled"})
    assert r.status_code == 200 and r.json()["status"] == "cancelled"


def test_unknown_order_and_invalid_status(client):
    assert client.patch("/api/orders/999999/status", json={"to_status": "paid"}).status_code == 404
    order = make(client)
    r = client.patch(f"/api/orders/{order['id']}/status", json={"to_status": "refunded"})
    assert r.status_code == 422


def test_stats_excludes_cancelled_and_lists_all_statuses(client):
    amounts = {"pending": 1000, "paid": 2500, "shipped": 3300, "completed": 4200, "cancelled": 5000}
    for st, cents in amounts.items():
        make(client, amount=cents, status=st)
    make(client, amount=700, status="cancelled")

    body = client.get("/api/stats").json()
    valid_total = 1000 + 2500 + 3300 + 4200
    assert body["total_amount_cents"] == valid_total, body
    assert set(body["by_status"].keys()) == {"pending", "paid", "shipped", "completed", "cancelled"}
    assert body["by_status"]["cancelled"] == 2
    assert body["by_status"]["pending"] == 1
