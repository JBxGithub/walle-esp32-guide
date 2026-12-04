# 03 — 伺服器（xiaozhi-esp32-server）

## 1. 要咩環境

- Windows / Linux 均可（本專案用 Windows 11）
- **Python 3.11**（3.12+ 有部分依賴未支援）
- 4GB RAM 以上（FunASR 模型載入約 1.5GB）
- 唔需要 GPU（CPU 跑 SenseVoiceSmall，一句 2–3 秒）

## 2. 安裝

```bash
git clone https://github.com/xinnan-tech/xiaozhi-esp32-server
cd xiaozhi-esp32-server/main/xiaozhi-server
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # Windows
# .venv/bin/pip install -r requirements.txt          # Linux
```

第一次跑會自動下載 ASR/VAD 模型到 `models/`（約 1GB，要等）。

```bash
.venv/Scripts/python app.py
```

預設：
- **8000**：WebSocket（裝置對話）
- **8003**：HTTP（OTA 設定下發、vision）

## 3. `config.yaml` 逐段（去敏感化）

完整可抄版本：`examples/config.yaml.example`

```yaml
server:
  ip: 0.0.0.0
  port: 8000
  http_port: 8003
  websocket: wss://<your-ws-domain>/xiaozhi/v1/   # 出街用；內網測試可填 ws://<lan-ip>:8000/xiaozhi/v1/
  timezone_offset: 8
  auth:
    enabled: false          # 內網自用可關；出街建議開並設 allowed_devices
  mqtt_gateway: null        # 唔用 MQTT（本專案只用 WebSocket）
```

### 模組選擇

```yaml
selected_module:
  VAD: SileroVAD
  ASR: FunASR
  LLM: GeminiLLM
  TTS: EdgeTTS
  Memory: nomem
  Intent: function_call      # 一定要 function_call，否則 AI 唔會 call 工具
```

### VAD（幾時判斷你講完）

```yaml
VAD:
  SileroVAD:
    type: silero
    threshold: 0.5
    threshold_low: 0.3
    min_silence_duration_ms: 1200   # 停 1.2 秒當講完；太細會截句，太大會慢
```

> 粵語講嘢句中有停頓，**1200ms 係實測甜點**（700ms 會斬半句）。

### ASR

```yaml
ASR:
  FunASR:
    type: fun_local
    model_dir: models/SenseVoiceSmall   # 支援粵語（yue）自動辨識
    output_dir: tmp/
    language: auto
```

### TTS

```yaml
TTS:
  EdgeTTS:
    type: edge
    voice: zh-HK-HiuGaaiNeural   # 粵語女聲；男聲 zh-HK-WanLungNeural
    pitch: 32                    # 音調（+/-Hz），32 較自然
    rate: 12                     # 語速 +12%
    output_dir: tmp/
    tts_timeout: 15
```

> EdgeTTS 係微軟免費端點，**唔需要 key**，但要能連外網。

### 角色提示詞

```yaml
prompt: |
  你係 Walle，講嘢自然親切，全程用粵語口語。
  - 簡短精準，一句講得清就一句
  - 遇到要用電腦查嘅嘢，就 call 工具，再用結果自然講返出嚟
```

### 工具調用超時（好重要）

```yaml
tool_call_timeout: 180   # 秒。call 外部 agent／慢 API 要留夠，30 秒一定死
```

### 連線空閒

```yaml
close_connection_no_voice_time: 120   # 120 秒冇聲就關連線（省電正常）
```

## 4. MCP 工具（可選）

`data/.mcp_server_settings.json`（去敏感化版見 `examples/mcp_server_settings.example.json`）：

```json
{
  "mcpServers": {
    "my-tools": {
      "command": "<venv>/Scripts/python.exe",
      "args": ["<path>/my_mcp.py"],
      "env": {}
    }
  }
}
```

MCP 係**連線後異步載入（約 2 秒）**，所以第一個問題可能未有工具。
本專案喺 `connection.py` 加咗「等 `finish_init` 最多 10 秒」先 call LLM，解決「首句話自己冇工具」。

## 5. 出街：Cloudflare Tunnel（唔使開 router port）

```bash
cloudflared tunnel create walle
# ~/.cloudflared/config.yml
```

```yaml
tunnel: <tunnel-id>
credentials-file: C:\Users\<you>\.cloudflared\<tunnel-id>.json
ingress:
  - hostname: <your-ws-domain>
    service: http://127.0.0.1:8000
  - hostname: <your-ota-domain>
    service: http://127.0.0.1:8003
  - service: http_status:404
```

```bash
cloudflared tunnel route dns walle <your-ws-domain>
cloudflared tunnel route dns walle <your-ota-domain>
cloudflared tunnel run walle
```

要點：
- 固件 `CONFIG_OTA_URL` 指 `https://<your-ota-domain>/xiaozhi/ota/`
- OTA 回應會派 `wss://<your-ws-domain>/xiaozhi/v1/`（`config.yaml` 嘅 `server.websocket`）
- Cloudflare 強制 **TLS 1.3**，固件要開 `CONFIG_MBEDTLS_SSL_PROTO_TLS1_3`
- 唔好用 `cloudflared | tee` 之類 pipe，Windows 下會塞管凍結；用 log 檔

## 6. Windows 服務化（Task Scheduler）

用排程而唔係手開 cmd，好處：登出都跑、可以自動重啟、有 log。

```bat
@echo off
cd /d <server-dir>
set "USERPROFILE=C:\Users\<you>"
set "APPDATA=C:\Users\<you>\AppData\Roaming"
set "LOCALAPPDATA=C:\Users\<you>\AppData\Local"
set "PATH=%CD%;%CD%\Library\bin;%CD%\.venv\Scripts;%PATH%"
".venv\Scripts\python.exe" app.py >> logs\server-out.log 2>> logs\server-err.log
```

```bat
schtasks /create /tn Walle-Server  /tr <path>\walle-server.bat  /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /create /tn Walle-Tunnel  /tr <path>\walle-tunnel.bat  /sc ONLOGON /ru <you> /it /rl HIGHEST /f
schtasks /run /tn Walle-Server
```

> `Library\bin` 係放 `opus.dll` 同依賴；漏咗會 `ImportError: DLL load failed`。
> 如果行 SYSTEM 帳戶，一定要手動設 `USERPROFILE`／`APPDATA`（SYSTEM 冇你嘅 profile）。

## 7. 驗證清單

```bash
# 1) 兩個 port 有聽
netstat -ano | findstr :8000
netstat -ano | findstr :8003

# 2) OTA 有回應（模擬裝置）
curl -X POST http://127.0.0.1:8003/xiaozhi/ota/ -H "Device-Id: AA:BB:CC:DD:EE:FF" -H "Content-Type: application/json" -d "{}"
# → 應回 {"websocket":{"url":"wss://<your-ws-domain>/xiaozhi/v1/"}, ...}

# 3) 有人講嘢時 log 應見：
#    识别文本: ... / 大模型收到用户消息: ... / 发送第一段语音: ...
```
