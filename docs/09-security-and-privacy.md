# 09 — 安全與私隱（上 GitHub 前必讀）

本 repo 嘅前提：**寧願少寫一句，都唔好漏一條 key。**

## 1. 絕對唔可以入 git 嘅東西

| 類別 | 例子 | 為何 |
|---|---|---|
| LLM／雲端 key | `AQ.Ab...`（Gemini）、`sk-...`、`mk-...`（Tavily） | 一貼就等於送錢送資料 |
| OAuth 憑證 | `credentials.json`、`auth.json`、refresh token | 可以長期讀你 Gmail／Drive |
| 服務 token | A2A token、Discord/Telegram bot token、webhook URL | 可以冒充你 send message |
| 密碼 | PG 密碼、router 密碼、WiFi 密碼 | |
| 個人資料 | 真實姓名、email、電話、地址、車牌 | |
| 網絡指紋 | 真實域名（隧道）、公網 IP、LAN IP、MAC、Device-ID | 可以被掃描／攻擊 |
| 錄音／樣本 | `*.wav`（自己把聲）、voice clone 素材 | 生物特徵 |
| 資料庫／log | `*.db`、`server-out.log` | 內含對話、email 標題 |

## 2. 本 repo 嘅 placeholder 對照表

| 真實值 | 本 repo 用 |
|---|---|
| Gemini API key | `<YOUR_GEMINI_API_KEY>` |
| 隧道域名 `xxx.example.com` | `<your-ws-domain>` / `<your-ota-domain>` |
| LAN IP `192.168.x.x` | `<lan-ip>` |
| 裝置 MAC | `AA:BB:CC:DD:EE:FF` |
| Gmail | `you@example.com` |
| Windows 用戶名 | `<you>` |
| token | `<TOKEN>` |

## 3. `.gitignore` 必備（本 repo 已包）

```gitignore
# secrets
config.yaml
.env
*.key
credentials.json
auth.json
token*.json

# logs / db / audio
logs/
*.log
*.db
*.wav

# build
build/
managed_components/
sdkconfig
sdkconfig.old
*.bin
```

> 注意：**已 commit 過嘅檔案，加 .gitignore 之後仍然喺歷史裡**。
> 一旦漏過，要當條 key 已經洩漏 → 即刻輪換，唔好只係刪檔。

## 4. commit 前自動掃描

```bash
python scripts/check_secrets.py .
```

會掃：常見 key 前綴、長 hex、email、IP、`C:\Users\<name>`、MAC、你嘅真實域名。
有任何 hit 就唔好 commit。

## 5. 一旦漏咗（事故處理）

1. **即刻輪換**該 key／token（唔係刪檔）
2. Google：`myaccount.google.com/permissions` 撤銷 app
3. GitHub：如果已 push，用 `git filter-repo` 清歷史 **＋** force push，
   但記住：GitHub 上一定已經有人 fork／cache，所以輪換係唯一可靠做法
4. 檢查有冇異常用量（API billing、Gmail sent、Calendar 新增事件）

## 6. 執行期安全邊界（唔止 git）

| 風險 | 建議 |
|---|---|
| 語音可以被誘導做危險操作 | agent 只開唯讀工具；危險操作要人手批准 |
| bridge 冇 auth | 只綁 `127.0.0.1`；唔好開防火牆 port |
| 裝置 auth 關閉 | 出街要開 `server.auth.enabled` 並設 `allowed_devices` |
| 對話內容落地 | server log 會記 text；定期清；考慮加密磁碟 |
| 第三方 TTS | EdgeTTS 會把回覆文字送去微軟；要 100% 本地就換本地 TTS |
| 麥克風長開 | 卡片機型本來就係咁；在意就加硬件 mute 開關 |

## 7. 本 repo 自我聲明

- 冇包含任何真實 key、token、密碼
- 冇包含真實域名／IP／MAC／email
- 冇包含錄音樣本、資料庫、log
- 所有設定值為 placeholder 或公開預設值
