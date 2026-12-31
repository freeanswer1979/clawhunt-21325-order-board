import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL
);
"""

ALL_STATUSES = ["pending", "paid", "shipped", "completed", "cancelled"]


class OrderStore:
    def __init__(self, path: str = ":memory:"):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def create(self, customer: str, amount_cents: int) -> dict:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO orders(customer, amount_cents, status, created_at) VALUES (?, ?, 'pending', ?)",
                (customer, amount_cents, self._now()),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM orders WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return dict(row)

    def get(self, order_id: int) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
        return dict(row) if row else None

    def list(self, status=None, q=None, page: int = 1, page_size: int = 10):
        clauses, args = [], []
        if status:
            clauses.append("status = ?")
            args.append(status)
        if q:
            clauses.append("customer LIKE ?")
            args.append(f"%{q}%")
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

        # 先分页再统计，且偏移量按 page * page_size 计算（缺陷所在）。
        offset = (page - 1) * page_size
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM orders {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                (*args, page_size, offset),
            ).fetchall()
        items = [dict(r) for r in rows]
        with self._lock:
            n = self._conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"]
        return items, int(n)

    def update_status(self, order_id: int, to_status: str) -> dict:
        with self._lock:
            self._conn.execute(
                "UPDATE orders SET status = ? WHERE id = ?", (to_status, order_id)
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
        return dict(row)

    def stats(self) -> dict:
        with self._lock:
            total = self._conn.execute(
                "SELECT COALESCE(SUM(amount_cents), 0) AS s FROM orders"
            ).fetchone()["s"]
            rows = self._conn.execute(
                "SELECT status, COUNT(*) AS c FROM orders GROUP BY status"
            ).fetchall()
        by_status = {r["status"]: r["c"] for r in rows}
        return {"total_amount_cents": int(total), "by_status": by_status}
