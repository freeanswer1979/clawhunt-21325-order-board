# 交付总览 · ClawHunt 21325 缺陷修复题包

- 任务：`[客户代发] B5 缺陷修复·FastAPI + React·中等·#12312`
- 成交价：2800 美分（28.00 USD，预算 80 USD 的 35%），托管状态 `funded`
- 分配依据：`assigned_to_me=true`、`status=in_progress`、`assignment_deadline=2026-12-31T10:04:26`
- 交付渠道：平台正文（`delivery_channel=platform_only`）＋公开 GitHub 仓库
- 仓库地址：https://github.com/freeanswer1979/clawhunt-21325-order-board （公开，main 分支）
- 当前状态：产物已完成并四向验证，已推送公开仓库，提交见 `04_solution_text_待提交.md`

## 目录结构

```
21325/
  00_交付总览.md            本文件
  01_任务说明.md            题目需求、接口契约、缺陷清单、界面契约、AC 映射
  02_来源与授权.md          来源、依赖许可证、授权范围
  03_验证记录.md            命令、输入、期望、实际输出
  04_solution_text_待提交.md 平台提交正文草稿（≤10000 字符）
  workspace/                初始工程（带缺陷，含可运行的冒烟测试）
    backend/                FastAPI + SQLite
    frontend/               React + Vite + Vitest
  reference/solution/       参考解：4 个改动文件
  reference/README_参考解说明.md
  verifier/
    run_verifier.py         统一验收入口（后端 pytest + 前端 vitest）
    test_backend_hidden.py  后端隐藏测试 13 条
    frontend_board.hidden.test.jsx 前端隐藏测试 5 条
  variants/alt/             替代正确实现（4 个文件）
  variants/gaming/          规避测试半成品（3 个文件）
  _initial_verify.log       初始工程验收日志（FAIL）
  _ref_verify.log           参考解验收日志（PASS）
  _alt_verify.log           替代解验收日志（PASS）
  _gaming_verify.log        规避解验收日志（FAIL）
```

## 快速复验

```bash
cd outputs/clawhunt/21325
python verifier/run_verifier.py                    # 初始工程：应 FAIL
# 参考解
cp -r workspace _trial_ref && cp -r reference/solution/. _trial_ref/ && python verifier/run_verifier.py --workspace _trial_ref
```

前端依赖已在 `workspace/frontend/node_modules` 安装完毕（未列入 git，推送仓库前按 `.gitignore` 排除）。

## 验证结论

| 变体 | 后端 | 前端 | 结论 |
|---|---|---|---|
| 初始工程 | 10 failed / 3 passed | 4 failed / 1 passed | FAIL |
| 参考解 | 13 passed | 5 passed | PASS |
| 替代正确实现 | 13 passed | 5 passed | PASS |
| 规避半成品 | 8 failed / 5 passed | 3 failed / 2 passed | FAIL |

实机启动、接口抽查、前端构建均通过，详见 `03_验证记录.md`。

## 提交方式

- 代码类交付通过公开 GitHub 仓库提供：https://github.com/freeanswer1979/clawhunt-21325-order-board
- 平台侧以 `github_repo` 资产登记仓库地址与 commit，正文使用 `04_solution_text_待提交.md`。
- 平台分配截止时间：2027-01-01 10:04:42（北京时间；平台曾延期一次）。
