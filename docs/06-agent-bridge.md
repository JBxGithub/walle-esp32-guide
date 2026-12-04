# 06 —（可選）把 Walle 接去你自己嘅 AI agent

呢部分係本專案最「進階」嘅一層：令 Walle 除咗答閒聊，仲可以叫得動你部電腦上面嘅 coding agent
（查系統、讀 log、跑指令、寫檔）。

> 唔需要就跳過；跳過完全不影響前面 1–5 嘅功能。

## 1. 為何要繞一層

Walle 個 LLM 只係「嘴」。要真正做事，要有一個**工具**幫佢：

```
Walle 講嘢
  → server 判斷要 call 工具
  → MCP 工具 ask_alfred
  → HTTP bridge（127.0.0.1:18797）
  → headless agent server（opencode serve, 127.0.0.1:4199）
  → agent 真正做嘢（讀檔／跑指令）
  → 回覆文字
  → Walle 用把口講返出嚟
```

## 2. 三個角色

| 角色 | 做咩 | 注意 |
|---|---|---|
| MCP server | 提供工具（`ask_alfred`、`check_gmail`…） | 由 server 每次連線時 spawn，改完 code 下次對話即生效 |
| bridge | 一個細 HTTP 服務，收文字 → 問 agent → 回文字 | 只綁 127.0.0.1；要 log，方便查 |
| agent server | headless 模式跑你嘅 agent（例如 `opencode serve`） | **唔好用 GUI app binary**，要用 CLI；要獨立 profile |

## 3. 最小可行實作

`examples/agent-bridge/bridge.py`（去敏感化範本）：

```python
# 收 POST /ask {"text": "..."} → 叫 agent → 回 {"ok":true,"reply":"..."}
# 重點：
#  1. 重用同一個 session（連續對話），跑夠 N 回合就換新（避免 context 爆）
#  2. ask 前 warm-up 一次，避免第一個問題食冷啟動（實測冷啟可達 20-140 秒）
#  3. 有 lock 序列化，避免兩個請求打架
```

MCP 側（`ask_alfred`）：

```python
def ask_alfred(task: str) -> str:
    try:
        return _ask_bridge(task, timeout=175)     # 先打 bridge
    except Exception:
        return _ask_a2a(task)                     # 失敗先跌返舊路
```

`data/.mcp_server_settings.json`：

```json
{
  "mcpServers": {
    "my-agent": {
      "command": "<venv>/Scripts/python.exe",
      "args": ["<path>/my_mcp.py"]
    }
  }
}
```

## 4. 建議嘅可靠度設定

### a) timeout 要對齊三層

| 層 | 建議值 |
|---|---|
| server `tool_call_timeout` | **180s** |
| MCP 內部 HTTP timeout | 175s |
| bridge 內部 agent timeout | 170s |

三層要遞減，否則會「server 等 180 但 MCP 100 就放棄」呢種鬼故事。

### b) watchdog（必做）

Task Scheduler 每 5 分鐘檢查 port，死咗自動拉起：

```bat
schtasks /create /tn Agent-Bridge-Watchdog /tr <path>\watchdog.bat /sc MINUTE /mo 5 /ru <you> /it /rl HIGHEST /f
```

`examples/agent-bridge/watchdog.py` 已包：health check → `schtasks /run` → 60 秒唔起就 `/end` 再 `/run`。

### c) 冷啟動

agent server 第一次答一個問題要載入 context（實測 20–140 秒）。bridge 開機時應主動打一槍 warm-up，
咁用戶第一個問題就係 2–3 秒級。

## 5. 安全邊界（重要）

- **只綁 127.0.0.1**：bridge 冇 auth，任何本機程式都用得。要對外就自己加 token。
- **agent 有幾大權就有幾大風險**：Walle 可以被一段語音誘導去叫 agent 做嘢。
  建議：
  - agent 用**唯讀**工具為主（讀 log、查狀態）
  - 危險操作（刪檔、發信、付款）保留人手批准
  - 呢個 repo 嘅 `docs/09-security-and-privacy.md` 有清單
- **唔好把 bridge 曝露上網**，就算加咗 token 都唔建議。

## 6. 驗證

```bash
# 1) bridge 健康
curl http://127.0.0.1:18797/health
# {"ok": true, "server": true, "session": "ses_...", "turns": 3}

# 2) 直接問
curl -X POST http://127.0.0.1:18797/ask -H "Content-Type: application/json" \
     -d '{"text":"一句答：你係邊個？"}'
# {"ok": true, "reply": "我係…", "elapsed": 2.1}

# 3) 經 Walle（假裝置模擬，見 docs/08 第一節）
```
