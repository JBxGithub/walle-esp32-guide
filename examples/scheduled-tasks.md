# 排程（Windows Task Scheduler）

本專案用 5 個 task。全部以**登入用戶**身分跑（`/it`），因為要用你 profile 嘅金鑰。
唔好用 SYSTEM：`USERPROFILE` 唔同，LLM／Google 憑證會搵唔到。

| Task | 做咩 | 觸發 |
|---|---|---|
| `Walle-Server` | xiaozhi-server（8000/8003） | ONLOGON |
| `Walle-Tunnel` | cloudflared | ONLOGON |
| `Agent-Serve` | headless agent server（4199） | ONLOGON |
| `Agent-Bridge` | bridge（18797） | ONLOGON |
| `Agent-Bridge-Watchdog` | 每 5 分鐘健康檢查 | MINUTE /5 |

## 建立

```bat
schtasks /create /tn Walle-Server /tr <path>\walle-server.bat /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /create /tn Walle-Tunnel /tr <path>\walle-tunnel.bat /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /create /tn Agent-Serve  /tr <path>\agent-serve.bat  /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /create /tn Agent-Bridge /tr <path>\agent-bridge.bat /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /create /tn Agent-Bridge-Watchdog /tr <path>\watchdog.bat /sc MINUTE /mo 5 /ru <you> /it /rl HIGHEST /f
```

## 啟動 / 重啟

```bat
schtasks /end /tn Walle-Server
schtasks /run /tn Walle-Server
```

> 改完 `config.yaml` 或者 MCP 清單要重啟 server；改 MCP 工具嘅 **.py** 唔使 —— 
> 每次裝置連線都會 spawn 新嘅 MCP process。

## 檢查

```bat
schtasks /query /tn Walle-Server /v /fo LIST | findstr "Status Last"
```

`Last Result: 267009` = 執行中（正常）。
`267014` = 被終止（如果有人手 kill 過）。

## 一個 .bat 範本

```bat
@echo off
cd /d <工作目錄>
set "PATH=<需要的路徑>;%PATH%"
"<python.exe>" "<script.py>" >> "<log>" 2>> "<errlog>"
```

要點：
- **只用 ASCII** 寫 `.bat`（中文註解會令 cmd 亂解，出現「'翻譯層' is not recognized」）
- 唔好用 pipe（`| tee`）—— log 會塞
