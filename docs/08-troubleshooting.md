# 08 — 除錯（全部係真實踩過）

## 0. 快速診斷表

| 症狀 | 先睇邊度 |
|---|---|
| 完全冇反應 | 8000/8003 有冇聽；裝置有冇連（server log `conn - Headers`） |
| 有聽但答錯／唔答 | `logs/server-out.log` 有冇 `llm失败` |
| 答得好慢 | 係 tool call 慢？睇係咪 timeout；睇 bridge log |
| 畫面唔對 | 固件版本？有冇燒資產？ |
| 自己打斷自己 | AEC 有冇開 |

## 1. 假裝置模擬（唔使塊板都可以試）

真板唔喺手都可以測成條鏈：

```python
import asyncio, json, websockets

URI = "ws://127.0.0.1:8000/xiaozhi/v1/?device-id=AA:BB:CC:DD:EE:FF&client-id=AA:BB:CC:DD:EE:FF"
HELLO = {"type": "hello", "version": 1, "transport": "websocket",
         "audio_params": {"format": "opus", "sample_rate": 24000, "channels": 1, "frame_duration": 60}}

async def main():
    async with websockets.connect(URI, max_size=2**22) as ws:
        await ws.send(json.dumps(HELLO))
        await ws.recv()                                  # welcome
        await ws.send(json.dumps({"type": "listen", "state": "detect",
                                  "mode": "auto", "text": "你好呀"}, ensure_ascii=False))
        while True:
            raw = await ws.recv()
            if isinstance(raw, bytes):
                continue                                 # opus 音頻，跳過
            m = json.loads(raw)
            if m.get("type") == "tts" and m.get("text"):
                print("TTS:", m["text"])
            if m.get("type") == "tts" and m.get("state") == "stop":
                break

asyncio.run(main())
```

要點：
- `type: listen / state: detect` 等於「假裝 ASR 認到呢句」
- 回覆內容喺 `tts.text`；`llm` 只帶 emotion
- 呢個係**另一個 session**，唔會喺真板出聲

## 2. 首句「我冇呢個工具」

**成因**：MCP 工具係連線後異步載入（約 2 秒），第一個問題時工具清單仲未包含 MCP。
**症狀**：模型答「我呢度冇 ask_xxx 呢個工具喎」。
**修法**（`core/connection.py`）：組 functions 之前等 `finish_init`：

```python
if (self.intent_type == "function_call"
        and getattr(self, "func_handler", None) is not None
        and not getattr(self.func_handler, "finish_init", True)):
    waited = 0.0
    while waited < 10.0 and not getattr(self.func_handler, "finish_init", True):
        time.sleep(0.2); waited += 0.2
```

驗證 log：`MCP 工具等載入 2.0s` 之後即刻 `执行工具: ask_xxx`。

## 3. 工具調用超時

```
ERROR 工具调用超时或异常: ask_alfred
```

- server 側係 `config.yaml` `tool_call_timeout`（預設 30 秒 → 一定要加大）
- 三層 timeout 要遞減：server 180 / MCP 175 / bridge 170
- 冷啟動可以食 20–140 秒，所以 bridge 要 warm-up

## 4. TTS 截句（講到一半斷）

成因：VAD `min_silence_duration_ms` 太細（粵語句中有停頓）。
修法：`700` → `1200`。太大又會慢，1200 係甜點。

## 5. 講嘢時自己插嘴

成因：冇開硬件 AEC。修法：`CONFIG_USE_DEVICE_AEC=y`，並確認板定義有 `AUDIO_INPUT_REFERENCE=true`。

## 6. 板不停重啟

| 可能 | 驗證 |
|---|---|
| 觸控 I²C 錯誤 → `abort()` | serial log 見 `ESP_ERROR_CHECK failed` + CST9217 |
| 記憶體不足 | serial log `ENOMEM`／`free sram` 好細 |
| TLS 握手失敗 | log 見 `mbedtls` error |

觸控問題：把 `esp_lvgl_port_touch.c` 嘅 `ESP_ERROR_CHECK(...)` 改為只 log 唔 abort。

## 7. 板連咗去唔識嘅 server

成因：NVS 殘留官方 OTA URL（`api.tenclass.net` / `xiaozhi.me`）。
修法：固件 `ota.cc` 加攔截，或在 menuconfig 改 `CONFIG_OTA_URL`，再清 NVS 重新 provision。

## 8. OTA 200 但派錯地址

```bash
curl -X POST http://127.0.0.1:8003/xiaozhi/ota/ \
  -H "Device-Id: AA:BB:CC:DD:EE:FF" -H "Content-Type: application/json" -d '{}'
```

回傳 `websocket.url` 應該係你 `config.yaml` 嘅 `server.websocket`。
如果係 `wss://<lan-ip>:8000/...` 而你在外面，就會連唔到 —— 改成域名。

## 9. Cloudflare Tunnel 斷斷續續

- 唔好用 pipe（`cloudflared | tee log`）→ Windows 緩衝會塞死，改用 `>> log 2>&1`
- `QUIC stream timeout` 之後自動重連係正常
- TLS 一定 1.3（CF 強制），固件要開對應選項

## 10. 服務死咗冇人拉返（最痛）

**實測**：bridge／agent server 死咗 5 日，因為 task 只係 `ONLOGON` 觸發，冇 watchdog。
**修法**：每 5 分鐘 health check（`schtasks /sc MINUTE /mo 5`）＋ `/end` 再 `/run` 兜底。

## 11. 診斷指令速查

```bat
netstat -ano | findstr :8000
schtasks /query /tn Walle-Server /v /fo LIST | findstr "Status Last"
type logs\server-out.log | more
curl http://127.0.0.1:18797/health
```
