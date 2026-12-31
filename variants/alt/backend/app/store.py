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

    def get(self, order_id: int):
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
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM orders {where} ORDER BY id DESC", args
            ).fetchall()
        all_rows = [dict(r) for r in rows]
        start = (page - 1) * page_size
        return all_rows[start : start + page_size], len(all_rows)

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
            rows = [dict(r) for r in self._conn.execute("SELECT * FROM orders").fetchall()]
        by_status = {s: 0 for s in ALL_STATUSES}
        total = 0
        for r in rows:
            by_status[r["status"]] = by_status.get(r["status"], 0) + 1
            if r["status"] != "cancelled":
                total += int(r["amount_cents"])
        return {"total_amount_cents": total, "by_status": by_status}
