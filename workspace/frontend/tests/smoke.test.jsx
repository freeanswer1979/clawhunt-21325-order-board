import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import OrderBoard from "../src/components/OrderBoard.jsx";

function jsonResponse(body, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  });
}

describe("OrderBoard 冒烟", () => {
  beforeEach(() => {
    global.fetch = vi.fn((url) => {
      if (String(url).includes("/api/stats")) {
        return jsonResponse({
          total_amount_cents: 12000,
          by_status: { pending: 1, paid: 0, shipped: 0, completed: 0, cancelled: 0 },
        });
      }
      return jsonResponse({
        items: [
          {
            id: 1,
            customer: "冒烟客户",
            amount_cents: 12000,
            status: "pending",
            created_at: "2026-01-01T00:00:00+00:00",
          },
        ],
        total: 1,
        page: 1,
        page_size: 5,
      });
    });
  });

  it("渲染标题、统计、订单行与操作按钮", async () => {
    render(<OrderBoard />);
    expect(screen.getByRole("heading", { name: "订单履约看板" })).toBeTruthy();
    await waitFor(() => expect(screen.getByText("冒烟客户")).toBeTruthy());
    expect(screen.getByText("有效金额 ¥120.00")).toBeTruthy();
    expect(screen.getByRole("button", { name: "标记为已付款" })).toBeTruthy();
    expect(screen.getByText("第 1 / 1 页")).toBeTruthy();
  });
});
