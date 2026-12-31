# 参考解说明

`solution/` 只放相对 `workspace/` 发生改动的 4 个文件，按相同相对路径覆盖即可：

```bash
cp -r reference/solution/. <目标目录>/    # 目标目录是 workspace 的副本
python verifier/run_verifier.py --workspace <目标目录>
```

## 改动对照

| 文件 | 缺陷 | 修复要点 |
|---|---|---|
| backend/app/rules.py | 流转表与规格不一致（pending 可直达 shipped、cancelled 可回 pending） | 按规格重写 TRANSITIONS：pending→{paid,cancelled}、paid→{shipped,cancelled}、shipped→{completed}、completed/cancelled 为终态 |
| backend/app/store.py | 分页偏移写成 page * page_size；total 取当前页条数；统计含 cancelled 且缺状态键 | 偏移改 (page-1)*page_size；total 用独立 COUNT 查询（带同样筛选）；有效金额加 `status != 'cancelled'`；by_status 先铺满 5 个状态再填计数 |
| backend/app/main.py | 状态更新不做校验 | 同状态幂等返回 200；`can_transition` 不通过返回 409（状态不变）；未知订单 404；非法枚举由 Pydantic 返回 422 |
| frontend/src/components/OrderBoard.jsx | 搜索请求竞态；流转失败不回滚、无提示；流转成功不刷新统计；加载失败无提示 | 用 AbortController 取消过期请求并区分 AbortError；加载失败显示「加载失败，请稍后重试」；流转失败回滚原状态并显示「状态流转失败：…」；成功后刷新该行并重新拉取统计 |

参考解验收结果：后端 13/13 通过，前端 5/5 通过，结论 PASS。
