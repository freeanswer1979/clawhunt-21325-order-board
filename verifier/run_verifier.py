"""21325 题目包统一验收入口：后端隐藏测试 + 前端隐藏测试。

用法：
    python verifier/run_verifier.py                      # 验收 ../workspace（初始带缺陷项目）
    python verifier/run_verifier.py --workspace <目录>   # 验收参考解 / 其他候选实现

退出码：0 全部通过；1 存在失败或环境错误。
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

VERIFIER_DIR = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = VERIFIER_DIR.parent / "workspace"
STAGED_TEST = "_hidden_board.test.jsx"


def run(cmd, cwd, env=None, timeout=300):
    started = time.time()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr, time.time() - started


def verify(workspace: Path):
    backend = workspace / "backend"
    frontend = workspace / "frontend"
    results = {}

    # 1) 后端隐藏测试
    env = os.environ.copy()
    env["PYTHONPATH"] = str(backend) + os.pathsep + env.get("PYTHONPATH", "")
    code, out, err, secs = run(
        [sys.executable, "-m", "pytest", "-q", str(VERIFIER_DIR / "test_backend_hidden.py")],
        cwd=backend,
        env=env,
    )
    results["backend"] = {"passed": code == 0, "seconds": round(secs, 2), "output": (out + err)[-4000:]}

    # 2) 前端隐藏测试（临时拷入 tests/，跑完清理）
    src = VERIFIER_DIR / "frontend_board.hidden.test.jsx"
    dst = frontend / "tests" / STAGED_TEST
    if not (frontend / "node_modules").exists():
        results["frontend"] = {
            "passed": False,
            "seconds": 0,
            "output": "缺少 frontend/node_modules，请先在 frontend 目录执行 npm install",
        }
    else:
        shutil.copyfile(src, dst)
        try:
            npx = shutil.which("npx") or "npx"
            code, out, err, secs = run(
                [npx, "vitest", "run", f"tests/{STAGED_TEST}", "--reporter=verbose"],
                cwd=frontend,
                timeout=300,
            )
            combined = (out + err).replace("\r\n", "\n")
            import re

            combined = re.sub(r"\x1b\[[0-9;]*m", "", combined)
            summary = [
                line.strip()
                for line in combined.splitlines()
                if re.search(r"^\s*[✓×]\s", line) or line.strip().startswith(("Tests ", "Test Files "))
            ]
            results["frontend"] = {
                "passed": code == 0,
                "seconds": round(secs, 2),
                "output": "\n".join(summary) + "\n--- 末尾日志 ---\n" + combined[-2500:],
            }
        finally:
            if dst.exists():
                dst.unlink()

    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    print(f"验收目标：{workspace}")
    results = verify(workspace)
    overall = True
    print("\n========== 验收汇总 ==========")
    for name, label in (("backend", "后端隐藏测试"), ("frontend", "前端隐藏测试")):
        r = results[name]
        status = "PASS" if r["passed"] else "FAIL"
        overall = overall and r["passed"]
        print(f"- {label}: {status}（{r['seconds']}s）")
    print(f"\n最终结论：{'PASS（全部验收通过）' if overall else 'FAIL（存在未通过项）'}")
    print("\n---------- 明细 ----------")
    for name, label in (("backend", "后端"), ("frontend", "前端")):
        print(f"\n[{label}]")
        print(results[name]["output"].strip())
    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()
