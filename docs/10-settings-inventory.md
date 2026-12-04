# 10 — 全部設定一覽（改嘢前睇呢張表）

## 1. 固件（ESP32）

| 設定 | 檔案 | 值（本專案） |
|---|---|---|
| 板型 | `config.json` / `sdkconfig` | `waveshare/esp32-s3-touch-amoled-2.16` |
| 喚醒詞 | `config.json` → `sdkconfig_append` | `wn9_hiwalle_tts2`（Hi Walle） |
| 硬件 AEC | 同上 | `CONFIG_USE_DEVICE_AEC=y` |
| 送喚醒封包 | 同上 | `CONFIG_SEND_WAKE_WORD_DATA=n` |
| OTA 地址 | 同上 | `https://<your-ota-domain>/xiaozhi/ota/` |
| TLS | 同上 | 1.3，`KEEP_PEER_CERTIFICATE=y`，`HARDWARE_AES=n` |
| 監聽模式 | `application.cc` | `kListeningModeAutoStop` |
| 臉部尺寸 | board `.cc` | 眼 30（待機）／60（聽）／62（思考）；嘴 88×10 基準 |
| 聲波 | board `.cc` + `audio_service.cc` | 5 柱，8px 寬、22 間距、高 8–104；`rms*100/2500` |
| 思考亂跳 | board `.cc` | `rand(±26)` / `rand(-24..+10)` / 每 0.13–0.97s |
| 眨眼 | board `.cc` | 7 段曲線 ≈0.23s |
| 等回覆窗口 | `application.cc` | `IsAwaitingReply()` 120 秒上限 |

## 2. 伺服器

| 設定 | 檔案 | 值 |
|---|---|---|
| WS port | `config.yaml` | 8000 |
| HTTP/OTA port | `config.yaml` | 8003 |
| 對外 WS 位址 | `config.yaml` → `server.websocket` | `wss://<your-ws-domain>/xiaozhi/v1/` |
| 裝置認證 | `config.yaml` → `server.auth` | `enabled: false`（內網）／出街建議開 |
| 空閒斷線 | `close_connection_no_voice_time` | 120 秒 |
| 工具超時 | `tool_call_timeout` | **180 秒** |
| VAD | `VAD.SileroVAD` | threshold 0.5 / low 0.3 / silence **1200ms** |
| ASR | `ASR.FunASR` | SenseVoiceSmall，`language: auto` |
| TTS | `TTS.EdgeTTS` | `zh-HK-HiuGaaiNeural`，pitch 32，rate +12% |
| LLM | `LLM.GeminiLLM` | `gemini-3.8-flash`，key 只喺本機 |
| 意圖 | `selected_module.Intent` | `function_call` |
| 角色 | `prompt` | 粵語、簡短、要查電腦就 call 工具 |
| 錯誤句 | `system_error_response` | 繁體粵語 |

## 3. 工具（MCP）

| 設定 | 檔案 | 值 |
|---|---|---|
| MCP 清單 | `data/.mcp_server_settings.json` | 1 個 server（例：`alfred-link`） |
| 工具數 | 同上 | 12（可自行刪減） |
| 工具超時對齊 | 三處 | server 180 / MCP 175 / bridge 170 |

## 4. 排程（Windows）

| Task | 用途 | 觸發 |
|---|---|---|
| `Walle-Server` | xiaozhi-server | ONLOGON |
| `Walle-Tunnel` | cloudflared | ONLOGON |
| `Agent-Serve` | headless agent（4199） | ONLOGON |
| `Agent-Bridge` | bridge（18797） | ONLOGON |
| `Agent-Bridge-Watchdog` | 健康檢查 | 每 5 分鐘 |

## 5. 網絡

| 項 | 值 |
|---|---|
| 出街方式 | Cloudflare Named Tunnel（`walle-ws` / `walle-ota`） |
| 內網測試 | `ws://<lan-ip>:8000/xiaozhi/v1/` |
| TLS | 1.3（Cloudflare 強制） |
| VPN | Gemini 在香港需要；斷線會令 LLM 400 |

## 6. 帳號／授權

| 項 | 存放位置 | 可否 commit |
|---|---|---|
| Gemini API key | `config.yaml` | ❌ |
| QWeather key | `config.yaml → plugins` | ❌ |
| Google OAuth `credentials.json` | `%APPDATA%\gogcli\` | ❌ |
| Google refresh token | keyring（file backend） | ❌ |
| MCP/A2A token | `openclaw.json` 或 `.env` | ❌ |

## 7. 改完之後要做咩

| 改咗 | 要 |
|---|---|
| 固件任何 `.cc/.h/config.json` | `idf.py build` → `idf.py -p COM4 flash` → 睇 OTA log |
| `config.yaml` | 重啟 `Walle-Server`（`schtasks /end` + `/run`） |
| MCP 工具 `.py` | **唔使**重啟，下次裝置連線自動載入 |
| bridge `.py` | 重啟 `Agent-Bridge` |
| 排程 `.bat` | 唔使重啟，下次觸發生效 |
