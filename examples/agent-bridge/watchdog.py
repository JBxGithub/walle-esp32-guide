# -*- coding: utf-8 -*-
"""看門狗：每 5 分鐘檢查 agent server / bridge，死咗自動拉返。

實測教訓：曾經有兩個服務死咗 5 日冇人知，因為 task 只係 ONLOGON 觸發。
用 Task Scheduler：
    schtasks /create /tn Agent-Bridge-Watchdog /tr <path>\\watchdog.bat ^
             /sc MINUTE /mo 5 /ru <you> /it /rl HIGHEST /f
"""
import json
import subprocess
import time
import urllib.request
from pathlib import Path

LOG = Path(__file__).with_name("watchdog.log")

CHECKS = [
    ("Agent-Serve", "http://127.0.0.1:4199/api/health"),
    ("Agent-Bridge", "http://127.0.0.1:18797/health"),
]


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n"
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


def alive(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            json.loads(r.read() or b"{}")
        return True
    except Exception:
        return False


def run_task(task: str) -> None:
    r = subprocess.run(["schtasks", "/run", "/tn", task], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    log(f"schtasks /run {task} -> {r.returncode} {(r.stdout or r.stderr).strip()[:80]}")


def wait(url: str, seconds: int) -> bool:
    for _ in range(seconds // 3):
        time.sleep(3)
        if alive(url):
            return True
    return False


def main() -> None:
    for task, url in CHECKS:
        if alive(url):
            continue
        log(f"{task} 唔通（{url}），重啟")
        run_task(task)
        if wait(url, 60):
            log(f"{task} 已恢復")
            continue
        # task 顯示 Running 但實際死咗 → 強制 end 再 run
        subprocess.run(["schtasks", "/end", "/tn", task], capture_output=True)
        log(f"{task} /end 之後再 run")
        run_task(task)
        log(f"{task} 已恢復（end/run）" if wait(url, 90) else f"{task} 仍然唔通，要人手睇")


if __name__ == "__main__":
    main()
