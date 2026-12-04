# 11 — 佢實際可以做啲咩（同做唔到啲咩）

## 1. 一句話版本

> 一個**聽得明粵語、答得有性格、會用工具幫你查嘢**嘅桌面小機械人。
> 唔係智能喇叭，係「有張臉、有工具手」嘅語音入口。

## 2. 真實可用嘅場景

### 日常對話（零設定）
```
你：Hi Walle，今日好攰呀
佢：攰就唞下啦，我陪你傾陣。想講下咩事？
```
- 純閒聊、講笑、陪你講廢話
- 你講嘢有停頓都唔會斬句（VAD 1200ms）
- 佢講嘢時你插嘴會即刻停（硬件 AEC + abort）

### 問嘢／查資料（要 LLM＋插件）
```
你：幫我睇下今日香港天氣
佢：（call get_weather）今日多雲，23 至 27 度，帶件薄外套穩陣。
```
內建可開嘅工具：天氣、新聞、網上搜尋、音樂、計時/提醒（自行加）。

### 幫你操作電腦（要 MCP 工具，見 docs/06）
```
你：幫我睇下 server 有冇 error
佢：（call 你嘅 agent）最近 24 小時有 3 條 timeout，都係同一個 API。
```
可以做到：
- 查系統狀態、讀 log、睇檔案
- 跑已寫好嘅腳本、查資料庫
- 叫 agent 幫你寫／改 code（回覆會由佢讀出嚟）

### 個人資訊祕書（要 Google Auth，見 docs/05）
```
你：有冇新 email？
佢：（call check_gmail）有五封未讀，包括一封 Google 安全性警告，同三封滙豐交易通知。
```
- Gmail 搜尋／讀取（可設只讀）
- Google Calendar 查行程／加行程
- 可以加：Drive、Tasks、YouTube（改 scope 就得）

### 當「第二個螢幕」用
- 聽緊／諗緊／講嘢三種表情一眼睇得出，唔使望電腦
- 將來可以推通知上佢個 mon（協議有 `alert`／`custom` 訊息類型，要 server 側加 API）

## 3. 做得到，但要動手

| 想加 | 要改邊 |
|---|---|
| 新工具（例如「開燈」） | MCP server 加函數 + `config.yaml` 嘅 `function_call.functions` |
| 換聲（男聲／自己把聲） | `TTS.EdgeTTS.voice`，或換 GPT-SoVITS 類 provider |
| 換腦（本地 Ollama／DeepSeek） | `LLM` 模組換 provider，零改固件 |
| 換喚醒詞 | `config.json` + `idf.py build flash` |
| 新表情 | board `.cc` 嘅 `FaceMode` 加一個 case |
| 推文字上螢幕 | server 加一個 HTTP endpoint 送 `tts.sentence_start`／`custom` |

## 4. 明確做唔到（唔好期望）

| 期望 | 現實 |
|---|---|
| 講完即刻答（<1 秒） | 本地 ASR 2–3 秒 + LLM 1–3 秒 + TTS 串流；call 工具就 5–40 秒 |
| 離線全功能 | LLM 同 TTS 都要上網（要 100% 離線就要換本地 LLM + 本地 TTS） |
| 多人對話辨認 | 有 voiceprint 功能但要自己配；預設唔開 |
| 主動留意你（camera） | 板有相機位但本專案冇用；要自己加 |
| 100% 私隱 | 回覆文字會經 EdgeTTS（微軟）；對話會寫入 server log |
| 當智能家居中樞 | 冇 Zigbee/Matter；要經 Home Assistant 插件 |

## 5. 一句總結（適合貼去 README／post）

> 佢唔會幫你賺錢，但會令你屋企多把聲、多張臉，
> 同埋令你唔使開電腦都問得到「啲 log 有冇問題」。
