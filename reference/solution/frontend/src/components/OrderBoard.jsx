import { useCallback, useEffect, useState } from "react";
import { fetchOrders, fetchStats, updateOrderStatus } from "../api.js";

const STATUS_LABELS = {
  pending: "待付款",
  paid: "已付款",
  shipped: "已发货",
  completed: "已完成",
  cancelled: "已取消",
};

const NEXT_ACTIONS = {
  pending: [
    ["paid", "标记为已付款"],
    ["cancelled", "标记为已取消"],
  ],
  paid: [
    ["shipped", "标记为已发货"],
    ["cancelled", "标记为已取消"],
  ],
  shipped: [["completed", "标记为已完成"]],
  completed: [],
  cancelled: [],
};

const PAGE_SIZE = 5;

function yuan(cents) {
  return `¥${(cents / 100).toFixed(2)}`;
}

export default function OrderBoard() {
  const [orders, setOrders] = useState([]);
  const [total, setTotal] = useState(0);
  const [stats, setStats] = useState(null);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const refreshStats = useCallback(() => {
    fetchStats()
      .then((data) => setStats(data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    refreshStats();
  }, [refreshStats]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    fetchOrders({ status, q, page, pageSize: PAGE_SIZE, signal: controller.signal })
      .then((data) => {
        setOrders(data.items);
        setTotal(data.total);
        setError("");
        setLoading(false);
      })
      .catch((err) => {
        if (err && err.name === "AbortError") return;
        setError("加载失败，请稍后重试");
        setLoading(false);
      });
    return () => controller.abort();
  }, [status, q, page]);

  async function changeStatus(order, toStatus) {
    const previous = order.status;
    setOrders((prev) =>
      prev.map((o) => (o.id === order.id ? { ...o, status: toStatus } : o))
    );
    try {
      const updated = await updateOrderStatus(order.id, toStatus);
      setOrders((prev) => prev.map((o) => (o.id === order.id ? updated : o)));
      setError("");
      refreshStats();
    } catch (err) {
      setOrders((prev) =>
        prev.map((o) => (o.id === order.id ? { ...o, status: previous } : o))
      );
      setError(`状态流转失败：${err && err.message ? err.message : "请稍后重试"}`);
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section className="board">
      <header className="board-header">
        <h1>订单履约看板</h1>
        {stats && (
          <div className="stats">
            <span>有效金额 {yuan(stats.total_amount_cents)}</span>
            <span>
              共 {Object.values(stats.by_status).reduce((a, b) => a + b, 0)} 单
            </span>
          </div>
        )}
      </header>

      <div className="toolbar">
        <label>
          搜索客户
          <input
            value={q}
            placeholder="输入客户名称"
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
          />
        </label>
        <label>
          状态筛选
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">全部</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}

      <table>
        <thead>
          <tr>
            <th>编号</th>
            <th>客户</th>
            <th>金额</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.id}>
              <td>{order.id}</td>
              <td>{order.customer}</td>
              <td>{yuan(order.amount_cents)}</td>
              <td>{STATUS_LABELS[order.status] || order.status}</td>
              <td>
                {(NEXT_ACTIONS[order.status] || []).map(([to, label]) => (
                  <button key={to} type="button" onClick={() => changeStatus(order, to)}>
                    {label}
                  </button>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {loading && <p className="loading">加载中…</p>}
      {!loading && orders.length === 0 && <p className="empty">暂无订单</p>}

      <footer className="pager">
        <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
          上一页
        </button>
        <span>
          第 {page} / {totalPages} 页
        </span>
        <button
          type="button"
          disabled={page >= totalPages}
          onClick={() => setPage((p) => p + 1)}
        >
          下一页
        </button>
      </footer>
    </section>
  );
}
