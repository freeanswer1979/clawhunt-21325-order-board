import { useEffect, useRef, useState } from "react";
import { fetchOrders, fetchStats, updateOrderStatus } from "../api.js";

const STATUS_LABELS = {
  pending: "待付款",
  paid: "已付款",
  shipped: "已发货",
  completed: "已完成",
  cancelled: "已取消",
};

const ACTIONS = {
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
const fmt = (cents) => `¥${(cents / 100).toFixed(2)}`;

export default function OrderBoard() {
  const [state, setState] = useState({ orders: [], total: 0 });
  const [stats, setStats] = useState(null);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const seq = useRef(0);
  const statsSeq = useRef(0);

  function loadStats() {
    const my = ++statsSeq.current;
    fetchStats()
      .then((data) => {
        if (my === statsSeq.current) setStats(data);
      })
      .catch(() => {});
  }

  useEffect(() => {
    loadStats();
  }, []);

  useEffect(() => {
    const my = ++seq.current;
    setBusy(true);
    fetchOrders({ status, q, page, pageSize: PAGE_SIZE })
      .then((data) => {
        if (my !== seq.current) return;
        setState({ orders: data.items, total: data.total });
        setError("");
        setBusy(false);
      })
      .catch(() => {
        if (my !== seq.current) return;
        setError("加载失败，请检查网络后重试");
        setBusy(false);
      });
  }, [status, q, page]);

  async function handleAction(order, to) {
    try {
      const updated = await updateOrderStatus(order.id, to);
      setState((prev) => ({
        total: prev.total,
        orders: prev.orders.map((o) => (o.id === order.id ? updated : o)),
      }));
      setError("");
      loadStats();
    } catch (e) {
      setError(`流转失败：${e.message}`);
    }
  }

  const totalPages = Math.max(1, Math.ceil(state.total / PAGE_SIZE));

  return (
    <section className="board">
      <header className="board-header">
        <h1>订单履约看板</h1>
        {stats && (
          <div className="stats">
            <span>有效金额 {fmt(stats.total_amount_cents)}</span>
            <span>共 {Object.values(stats.by_status).reduce((a, b) => a + b, 0)} 单</span>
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
            {Object.entries(STATUS_LABELS).map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && <div role="alert">{error}</div>}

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
          {state.orders.map((o) => (
            <tr key={o.id}>
              <td>{o.id}</td>
              <td>{o.customer}</td>
              <td>{fmt(o.amount_cents)}</td>
              <td>{STATUS_LABELS[o.status] || o.status}</td>
              <td>
                {(ACTIONS[o.status] || []).map(([to, label]) => (
                  <button key={to} type="button" onClick={() => handleAction(o, to)}>
                    {label}
                  </button>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {busy && <p>加载中…</p>}
      {!busy && state.orders.length === 0 && <p>暂无订单</p>}

      <footer className="pager">
        <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>
          上一页
        </button>
        <span>
          第 {page} / {totalPages} 页
        </span>
        <button type="button" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
          下一页
        </button>
      </footer>
    </section>
  );
}
