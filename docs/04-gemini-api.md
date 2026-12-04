# 04 — 接駁 Gemini API（大腦）

Walle 嘅「思考」係 Gemini。ASR／TTS 唔關 Gemini 事，所以就算 Gemini 死，佢仍然聽得明你講咩，只係答唔到。

## 1. 拎 API key

1. 去 **Google AI Studio**：`https://aistudio.google.com/apikey`
2. 用你嘅 Google 帳號登入 → **Create API key**
3. 揀（或新建）一個 Google Cloud project
4. 複製條 key（`AIza...` 開頭），**呢條就係秘密**，唔好貼去任何公開地方

> 想分開管理／限額：在 Google Cloud Console 為該 project 設 API 限制（只准 Generative Language API）、
> 再設每日配額。免費層有 rate limit，超咗會 429。

## 2. 放入伺服器設定

編輯 `xiaozhi-server/config.yaml`：

```yaml
selected_module:
  LLM: GeminiLLM

LLM:
  GeminiLLM:
    type: gemini
    api_key: "<YOUR_GEMINI_API_KEY>"     # ← 只放呢個檔，唔要 commit
    model_name: "gemini-3.8-flash"        # 想更強可換 gemini-3.8-pro（貴好多）
    http_proxy: ""                        # 香港/受限地區先需要，見 §4
    https_proxy: ""
```

重啟 server（Windows 用排程）：

```bat
schtasks /end /tn Walle-Server
schtasks /run /tn Walle-Server
```

## 3. 驗證

睇 `logs/server-out.log`，同 Walle 講一句，應該見到：

```
llm成功 GeminiLLM
大模型收到用户消息: ...
发送第一段语音: ...
```

如果見到：

| log | 意思 | 處理 |
|---|---|---|
| `llm失败` + `400` + `location` / `User location is not supported` | 地區封鎖 | 見 §4 |
| `429` | 免費額度用完 | 等一日 / 加 billing |
| `API key not valid` | key 貼錯／已刪 | 重新整條 |
| `thought_signature` / function call 相關錯誤 | SDK 版本太舊 | `pip install -U google-generativeai` |

## 4. 地區問題（香港常見）

Gemini API **唔支援香港地區 IP**，會回 `400 User location is not supported`。

三個做法（自行判斷風險與條款）：

1. **VPN／代理**：長期開一個穩定 VPN，並在 config 填 proxy：
   ```yaml
   http_proxy: "http://127.0.0.1:7890"
   https_proxy: "http://127.0.0.1:7890"
   ```
   缺點：VPN 斷 → Walle 答「系統有啲問題」。建議加 watchdog 或改用 §5。
2. **Vertex AI**（Google Cloud，支援地區較多）：改用 `vertexai` provider 或自行加 provider。
3. **換 LLM**：`config.yaml` 有 OpenAI 相容 provider，可以指去任何 Chat Completions 服務
   （例如 DeepSeek、Qwen、本地 Ollama）。

> 本專案實測：VPN 一斷就 `400 geo-block`，Walle 只會出罐頭錯誤句。
> 所以**唔好當佢係 production 服務**，家用玩可以接受。

## 5. 成本控制

- `gemini-*-flash` 一句對話（含 system prompt 約 6k tokens）大約幾分錢港幣。
- 想省：
  - system prompt 唔好塞太長（本專案 prompt 約 6.1k 字元，已經偏大）
  - 關閉唔用嘅工具（`Intent.function_call.functions` 只留需要嘅）
  - 設「每日對話上限」：在 Google Cloud 設 quota
- 想完全免費：改用本地 LLM（Ollama）— 質素差啲，但零成本、零 geo 問題。

## 6. 安全

- key 只存喺 `config.yaml`，並加落 `.gitignore`（本 repo 已預設）
- 唔好把 key 寫入固件（固件會經 OTA 更新，容易外洩）
- 定期在 AI Studio 輪換 key
- 如果曾經貼過 key 去對話／截圖／issue：**即刻刪除並重建**
