# Walle — ESP32-S3 語音桌面機械人（完整設定指南）

> 一部用 ESP32-S3 AMOLED 手錶板做嘅桌面 AI 夥伴：講「Hi Walle」就聽你講嘢，
> 自己嘅 server 做 ASR／LLM／TTS，畫面係一隻會聽、會諗、會講嘢嘅卡通臉。
> 本 repo 記錄**硬件、固件、伺服器、語音模型、Gemini、Google 授權、自訂表情**嘅全部設定同踩過嘅坑。

> ⚠️ 本 repo 內**冇任何 API key、token、密碼、真實 IP／域名／MAC／email**。
> 所有敏感值都用 `<...>` placeholder。你落地時自己填。

---

## 1. 成品係咩

**佢聽得明粵語、答得有性格、會用工具幫你查嘢。**

| 你講 | 佢做 |
|---|---|
| 「Hi Walle，今日好攰呀」 | 閒聊、陪你講廢話（本地 ASR＋Gemini＋粵語 TTS） |
| 「幫我睇下今日天氣」 | call 天氣工具，用一句話答你 |
| 「幫我睇下 server 有冇 error」 | 經 MCP 叫你自己嘅 agent 查 log，再讀出結果 |
| 「有冇新 email？」 | 查 Gmail／Calendar（要你自己授權，見 docs/05） |

完整能力同限制（包括「做唔到啲咩」）：`docs/11-what-it-can-do.md`

### 技術實作

| 能力 | 實作 |
|---|---|
| 喚醒詞 | 本地 WakeNet 模型 `wn9_hiwalle_tts2`（「Hi Walle」） |
| 聽 | 板上雙麥 → Opus → WebSocket → 本機 FunASR（SenseVoiceSmall，粵語） |
| 想 | Gemini（`gemini-3.8-flash`）＋ function calling（可 call 工具／問 agent） |
| 講 | EdgeTTS（`zh-HK-HiuGaaiNeural` 粵語）→ Opus → 板上喇叭 |
| 臉 | 自繪 LVGL StackChan 風臉：大眼、眨眼、嘴形、底部聲波柱、思考時眼球亂跳 |
| 對外 | Cloudflare Named Tunnel（唔使開 router port） |
| 延伸 | 可選 MCP 工具橋去自己嘅 coding agent（見 `docs/06-agent-bridge.md`） |

```
┌────────────┐   Wi-Fi / WSS    ┌──────────────────┐
│ Walle 板   │ ───────────────► │ Cloudflare Tunnel│
│ ESP32-S3   │ ◄─────────────── │  ws / ota        │
└────────────┘                  └────────┬─────────┘
                                         │
                                 ┌───────▼─────────┐
                                 │ 本機 xiaozhi    │  8000 WS（對話）
                                 │ server (Python) │  8003 HTTP（OTA）
                                 └───┬────┬────┬───┘
                        FunASR ◄────┘    │    └────► EdgeTTS
                     （本地 ASR）        │        （微軟雲端 TTS）
                                  Gemini API
                                （LLM＋工具）
```

---

## 2. 快速開始（5 步）

1. **硬件**：Waveshare ESP32-S3-Touch-AMOLED-2.16（或同級 480×480 AMOLED + ES8311/ES7210）
2. **固件**：ESP-IDF 5.5.x，`xiaozhi-esp32` 開源專案 + 本 repo 嘅設定（`docs/02-firmware.md`）
3. **伺服器**：`xiaozhi-esp32-server`，本機 Python 3.11 venv（`docs/03-server.md`）
4. **腦**：Gemini API key 放入 `config.yaml`（`docs/04-gemini-api.md`）
5. **（可選）Google 工具**：`gog` CLI ＋ OAuth 授權，令佢幫你查 Gmail／Calendar（`docs/05-google-auth.md`）

---

## 3. 文件索引

| 文件 | 內容 |
|---|---|
| `docs/01-hardware.md` | 板子規格、腳位、供電、注意事項 |
| `docs/02-firmware.md` | ESP-IDF 版本、sdkconfig 關鍵項、喚醒詞、OTA、build/flash 流程、本專案改動清單 |
| `docs/03-server.md` | xiaozhi-server 安裝、`config.yaml` 逐段解釋、port、Windows 服務化 |
| `docs/04-gemini-api.md` | 申請 Gemini key、模型選擇、VPN／地區問題、省錢設定 |
| `docs/05-google-auth.md` | `gog` CLI 安裝、Google Cloud OAuth client、授權流程、`invalid_grant` 修法 |
| `docs/06-agent-bridge.md` | 把機械人接去自己嘅 AI agent（MCP＋HTTP bridge），同安全邊界 |
| `docs/07-face-ui.md` | 自訂表情實作：狀態機、參數表、點樣調「聽緊／思考中／講嘢」 |
| `docs/08-troubleshooting.md` | 真實踩過嘅坑：斷線、首句冇工具、TTS 截句、boot loop… |
| `docs/09-security-and-privacy.md` | 上 GitHub 前必查清單、金鑰管理、私隱邊界 |
| `docs/10-settings-inventory.md` | 全部設定一覽（改嘢前睇呢張表） |
| `docs/11-what-it-can-do.md` | **佢實際做到啲咩／做唔到啲咩**（連例句） |
| `docs/12-support.md` | ☕ 支持（Stripe 打賞連結、錢用去邊、點樣唔用錢幫手） |
| `examples/` | 去敏感化嘅 `config.yaml` 片段、MCP 設定、bridge／watchdog 腳本、排程指令 |
| `scripts/check_secrets.py` | commit 前掃一次有冇漏 key／token／私隱 |

---

## 4. 呢個 repo 嘅設計原則

1. **所有秘密都喺本機**：金鑰只放 `config.yaml`／`.env`，永不進 git。
2. **唔靠雲端廠商綁死**：ASR 用本地 FunASR；想換 LLM／TTS 只改 `config.yaml`。
3. **一層一層加**：先「講嘢有回應」，再加工具、再加表情、最後才拉隧道出街。
4. **每個改動都要驗**：build exit code、flash hash、server log 有冇真實 session —— 冇證據唔算完成。

---

## 5. ☕ 支持（一杯咖啡）

呢個 repo 免費、無廣告、無追蹤。如果佢幫到你，可以請我飲杯咖啡：

| 貨幣 | 連結 |
|---|---|
| **HK$ 港幣** | https://buy.stripe.com/bJefZi0brdfecYl59r6Na00 |
| **US$ 美元** | https://buy.stripe.com/00w00kcYd3EE4rP8lD6Na01 |

> 純打賞，唔會解鎖任何功能。Stripe 托管，卡資料唔會經我。
> 詳情同「唔想付錢都可以點幫手」：`docs/12-support.md`

---

## 6. 授權

文件內容：CC BY 4.0。範例程式碼：MIT。
上游專案各自授權：`xiaozhi-esp32`（MIT）、`xiaozhi-esp32-server`（MIT）、`gog` CLI（見其 repo）。
