"""公开冒烟测试：验证服务能启动、创建订单能落库。缺陷修复的验收见隐藏测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402


def test_health():
    client = TestClient(create_app(":memory:"))
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_create_order_defaults_to_pending():
    client = TestClient(create_app(":memory:"))
    r = client.post("/api/orders", json={"customer": "测试客户", "amount_cents": 1000})
    assert r.status_code == 201
    data = r.json()
    assert data["status"] == "pending"
    assert data["amount_cents"] == 1000


def test_create_order_rejects_non_positive_amount():
    client = TestClient(create_app(":memory:"))
    r = client.post("/api/orders", json={"customer": "测试客户", "amount_cents": 0})
    assert r.status_code == 422


def test_stats_shape():
    client = TestClient(create_app(":memory:"))
    client.post("/api/orders", json={"customer": "甲", "amount_cents": 500})
    r = client.get("/api/stats")
    assert r.status_code == 200
    assert set(r.json().keys()) == {"total_amount_cents", "by_status"}
