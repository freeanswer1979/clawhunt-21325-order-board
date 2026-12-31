"""订单状态流转规则。

规格（见任务说明）：
    pending   -> paid, cancelled
    paid      -> shipped, cancelled
    shipped   -> completed
    completed -> 终态，不可再流转
    cancelled -> 终态，不可再流转
"""

STATUS_LABELS = {
    "pending": "待付款",
    "paid": "已付款",
    "shipped": "已发货",
    "completed": "已完成",
    "cancelled": "已取消",
}

# 初始代码里的流转表与规格不一致，且 update_status 没有调用它。
TRANSITIONS = {
    "pending": {"paid", "shipped", "cancelled"},
    "paid": {"shipped", "cancelled", "completed"},
    "shipped": {"completed", "cancelled"},
    "completed": {"shipped"},
    "cancelled": {"pending"},
}


def can_transition(current: str, target: str) -> bool:
    return target in TRANSITIONS.get(current, set())
