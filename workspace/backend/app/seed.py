"""向 ORDERS_DB 指向的数据库写入演示数据（幂等：已有订单则跳过）。"""
import os

from .store import OrderStore

DEMO = [
    ("星河贸易", 128000, "paid"),
    ("青禾工作室", 45900, "pending"),
    ("远山户外", 89900, "shipped"),
    ("南风文创", 32000, "completed"),
    ("北岸咖啡", 15600, "cancelled"),
    ("云帆物流", 233000, "paid"),
    ("松间书店", 7800, "pending"),
    ("白鹭设计", 61000, "shipped"),
    ("青禾工作室", 19900, "pending"),
    ("星河贸易", 88000, "completed"),
    ("海盐杂货", 4200, "cancelled"),
    ("远山户外", 145000, "paid"),
]

PATHS = {
    "pending": [],
    "paid": ["paid"],
    "shipped": ["paid", "shipped"],
    "completed": ["paid", "shipped", "completed"],
    "cancelled": ["cancelled"],
}


def main():
    store = OrderStore(os.environ.get("ORDERS_DB", "orders.db"))
    _, total = store.list(page=1, page_size=1)
    if total:
        print(f"已有 {total} 条订单，跳过写入")
        return
    for customer, cents, target in DEMO:
        order = store.create(customer, cents)
        for step in PATHS[target]:
            order = store.update_status(order["id"], step)
    print(f"演示数据写入完成：{len(DEMO)} 条")


if __name__ == "__main__":
    main()
