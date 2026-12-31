"""替代实现：用允许后继表描述流转规则。"""

STATUS_LABELS = {
    "pending": "待付款",
    "paid": "已付款",
    "shipped": "已发货",
    "completed": "已完成",
    "cancelled": "已取消",
}

NEXT_STATUSES = {
    "pending": ["paid", "cancelled"],
    "paid": ["shipped", "cancelled"],
    "shipped": ["completed"],
    "completed": [],
    "cancelled": [],
}


def can_transition(current: str, target: str) -> bool:
    return target in NEXT_STATUSES.get(current, [])
