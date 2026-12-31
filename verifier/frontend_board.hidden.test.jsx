import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent, within } from "@testing-library/react";
import OrderBoard from "../src/components/OrderBoard.jsx";

function jsonResponse(body, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  });
}

function order(overrides) {
  return {
    id: 1,
    customer: "客户甲",
    amount_cents: 10000,
    status: "pending",
    created_at: "2026-01-01T00:00:00+00:00",
    ...overrides,
  };
}

const BASE_STATS = {
  total_amount_cents: 10000,
  by_status: { pending: 1, paid: 0, shipped: 0, completed: 0, cancelled: 0 },
};

let originalFetch;

beforeEach(() => {
  originalFetch = global.fetch;
});

afterEach(() => {
  global.fetch = originalFetch;
});

describe("OrderBoard 隐藏验收", () => {
  it("加载失败时展示包含「加载失败」的告警，且不把旧数据当作加载成功", async () => {
    global.fetch = vi.fn((url) => {
      if (String(url).includes("/api/stats")) return jsonResponse(BASE_STATS);
      return jsonResponse({ detail: "boom" }, 500);
    });
    render(<OrderBoard />);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("加载失败");
  });

  it("搜索竞态：先发的旧请求后返回，不得覆盖后发的新结果", async () => {
    const deferred = () => {
      let resolve;
      let reject;
      const promise = new Promise((res, rej) => {
        resolve = res;
        reject = rej;
      });
      return { promise, resolve, reject };
    };
    const pendingByQ = {};
    const calls = [];

    global.fetch = vi.fn((url, opts = {}) => {
      const u = String(url);
      if (u.includes("/api/stats")) return jsonResponse(BASE_STATS);
      const parsed = new URL(u, "http://localhost");
      const q = parsed.searchParams.get("q") || "";
      calls.push(q);
      if (q === "张") {
        const d = deferred();
        pendingByQ["张"] = d;
        if (opts.signal) {
          opts.signal.addEventListener("abort", () => {
            const err = new Error("aborted");
            err.name = "AbortError";
            d.reject(err);
          });
        }
        return d.promise;
      }
      if (q === "张三") {
        const d = deferred();
        pendingByQ["张三"] = d;
        return d.promise;
      }
      return jsonResponse({ items: [], total: 0, page: 1, page_size: 5 });
    });

    render(<OrderBoard />);
    const input = screen.getByLabelText("搜索客户");
    await waitFor(() => expect(calls.length).toBeGreaterThanOrEqual(1));

    fireEvent.change(input, { target: { value: "张" } });
    await waitFor(() => expect(pendingByQ["张"]).toBeTruthy());

    fireEvent.change(input, { target: { value: "张三" } });
    await waitFor(() => expect(pendingByQ["张三"]).toBeTruthy());

    // 后发先返
    pendingByQ["张三"].resolve(
      jsonResponse({ items: [order({ id: 22, customer: "张三" })], total: 1, page: 1, page_size: 5 })
    );
    await screen.findByText("张三");

    // 旧请求此时才返回
    pendingByQ["张"].resolve(
      jsonResponse({
        items: [order({ id: 11, customer: "张飞" }), order({ id: 12, customer: "张三丰" })],
        total: 2,
        page: 1,
        page_size: 5,
      })
    );
    await new Promise((r) => setTimeout(r, 50));

    expect(screen.getByText("张三")).toBeTruthy();
    expect(screen.queryByText("张飞")).toBeNull();
    expect(screen.queryByText("张三丰")).toBeNull();
  });

  it("状态流转失败：回滚到原状态并展示包含「流转失败」的告警", async () => {
    global.fetch = vi.fn((url, opts = {}) => {
      const u = String(url);
      if (u.includes("/api/stats")) return jsonResponse(BASE_STATS);
      if ((opts.method || "GET").toUpperCase() === "PATCH") {
        return jsonResponse({ detail: "不允许从 pending 流转到 paid" }, 409);
      }
      return jsonResponse({
        items: [order({ id: 7, customer: "客户乙", status: "pending" })],
        total: 1,
        page: 1,
        page_size: 5,
      });
    });

    render(<OrderBoard />);
    const customerCell = await screen.findByText("客户乙");
    const row = customerCell.closest("tr");

    fireEvent.click(within(row).getByRole("button", { name: "标记为已付款" }));

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("流转失败");

    await waitFor(() => {
      const currentRow = screen.getByText("客户乙").closest("tr");
      expect(within(currentRow).getByText("待付款")).toBeTruthy();
      expect(within(currentRow).queryByText("已付款")).toBeNull();
      expect(within(currentRow).getByRole("button", { name: "标记为已付款" })).toBeTruthy();
    });
  });

  it("状态流转成功：行内状态更新，并重新拉取统计", async () => {
    let statsCalls = 0;
    global.fetch = vi.fn((url, opts = {}) => {
      const u = String(url);
      if (u.includes("/api/stats")) {
        statsCalls += 1;
        return jsonResponse(
          statsCalls === 1
            ? BASE_STATS
            : {
                total_amount_cents: 25000,
                by_status: { pending: 0, paid: 0, shipped: 1, completed: 0, cancelled: 0 },
              }
        );
      }
      if ((opts.method || "GET").toUpperCase() === "PATCH") {
        return jsonResponse(order({ id: 7, customer: "客户丙", status: "paid" }));
      }
      return jsonResponse({
        items: [order({ id: 7, customer: "客户丙", status: "pending" })],
        total: 1,
        page: 1,
        page_size: 5,
      });
    });

    render(<OrderBoard />);
    await screen.findByText("有效金额 ¥100.00");
    const row = screen.getByText("客户丙").closest("tr");

    fireEvent.click(within(row).getByRole("button", { name: "标记为已付款" }));

    await waitFor(() => {
      const currentRow = screen.getByText("客户丙").closest("tr");
      expect(within(currentRow).getByText("已付款")).toBeTruthy();
    });
    await screen.findByText("有效金额 ¥250.00");
    expect(statsCalls).toBeGreaterThanOrEqual(2);
  });

  it("分页按服务端 total 渲染，翻页携带 page 参数", async () => {
    global.fetch = vi.fn((url) => {
      const u = String(url);
      if (u.includes("/api/stats")) return jsonResponse(BASE_STATS);
      const parsed = new URL(u, "http://localhost");
      const page = Number(parsed.searchParams.get("page") || "1");
      const items =
        page === 1
          ? [order({ id: 12, customer: "第一页客户" })]
          : [order({ id: 8, customer: "第二页客户" })];
      return jsonResponse({ items, total: 12, page, page_size: 5 });
    });

    render(<OrderBoard />);
    await screen.findByText("第一页客户");
    expect(screen.getByText("第 1 / 3 页")).toBeTruthy();
    const next = screen.getByRole("button", { name: "下一页" });
    expect(next.disabled).toBe(false);

    fireEvent.click(next);
    await screen.findByText("第二页客户");
    expect(screen.getByText("第 2 / 3 页")).toBeTruthy();
  });
});
