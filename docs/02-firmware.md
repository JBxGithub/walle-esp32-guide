# 02 — 固件（xiaozhi-esp32）

## 1. 版本

| 件 | 版本 |
|---|---|
| ESP-IDF | **5.5.x**（本專案實測 5.5.6；上游亦支援 6.0.2，但本板 sdkconfig 以 5.5 為準） |
| 固件 | `xiaozhi-esp32`（開源，MIT） |
| 音頻／顯示組件 | 全部由 `idf.py` 自動拉 `managed_components` |

## 2. 目錄重點

```
xiaozhi-fw/
├─ main/
│  ├─ application.cc            # 主狀態機、協議事件、UI 狀態切換
│  ├─ audio/audio_service.*     # 麥克風／喇叭、Opus 編解碼（本專案加了音量輸出）
│  ├─ display/lcd_display.*     # LVGL 基礎畫面
│  ├─ boards/waveshare/esp32-s3-touch-amoled-2.16/
│  │   ├─ config.h              # 腳位
│  │   ├─ config.json           # 板子 build 設定（本專案鎖死喚醒詞／OTA／TLS）
│  │   └─ esp32-s3-touch-amoled-2.16.cc   # ★ 自訂臉部 UI 全部喺呢個檔
│  └─ protocols/websocket_protocol.cc     # WebSocket 傳輸
└─ sdkconfig                    # 由 config.json + build 產生
```

## 3. 關鍵 sdkconfig 項

| 設定 | 值 | 為何 |
|---|---|---|
| `CONFIG_IDF_TARGET` | `esp32s3` | 板型 |
| `CONFIG_ESPTOOLPY_FLASHSIZE_16MB` | `y` | 資產＋OTA |
| `CONFIG_BOARD_TYPE_WAVESHARE_ESP32_S3_TOUCH_AMOLED_2_16` | `y` | 選對 board factory |
| `CONFIG_USE_DEVICE_AEC` | `y` | 硬件回音消除（唔開會自己打斷自己） |
| `CONFIG_SR_WN_WN9_HIWALLE_TTS2` | `y` | 喚醒詞「Hi Walle」 |
| `CONFIG_SR_WN_WN9_NIHAOXIAOZHI_TTS` | `n` | 關掉預設「你好小智」 |
| `CONFIG_SEND_WAKE_WORD_DATA` | `n` | 唔送喚醒封包，避免打爆 TLS send buffer |
| `CONFIG_OTA_URL` | `https://<your-ota-domain>/xiaozhi/ota/` | 指自己 server |
| `CONFIG_MBEDTLS_SSL_PROTO_TLS1_3` | `y` | Cloudflare 強制 TLS1.3 |
| `CONFIG_MBEDTLS_HARDWARE_AES` | `n` | 本板硬件 AES 有相容問題，關掉較穩 |
| `CONFIG_USE_WECHAT_MESSAGE_STYLE` | `n` | 用自訂臉，唔要微信對話泡泡 |

> 喚醒詞想換：`idf.py menuconfig` → `Component config → ESP Speech Recognition → Wake word name`，
> 或者直接改 `config.json` 嘅 `sdkconfig_append`，再 `idf.py build`。

## 4. 鎖死設定（防 build 時被重置）

上游 `scripts/build.py` 會按 `config.json` 重寫 `sdkconfig`。本專案把重要值直接寫入
`config.json` → `builds[0].sdkconfig_append`，避免每次 rebuild 打回原形：

```json
"sdkconfig_append": [
  "CONFIG_USE_WECHAT_MESSAGE_STYLE=n",
  "CONFIG_BOARD_TYPE_WAVESHARE_ESP32_S3_TOUCH_AMOLED_2_16=y",
  "CONFIG_USE_DEVICE_AEC=y",
  "CONFIG_SEND_WAKE_WORD_DATA=n",
  "CONFIG_SR_WN_WN9_NIHAOXIAOZHI_TTS=n",
  "CONFIG_SR_WN_WN9_HIWALLE_TTS2=y",
  "CONFIG_OTA_URL=\"https://<your-ota-domain>/xiaozhi/ota/\"",
  "CONFIG_MBEDTLS_SSL_PROTO_TLS1_3=y",
  "CONFIG_MBEDTLS_SSL_KEEP_PEER_CERTIFICATE=y",
  "CONFIG_MBEDTLS_HARDWARE_AES=n"
]
```

## 5. Build / Flash

Windows（本專案做法，PowerShell 或 cmd）：

```bat
set IDF_TOOLS_PATH=C:\Espressif\tools
call C:\Espressif\esp-idf-v5.5\export.bat
set PATH=C:\Espressif\tools\tools\idf-exe\1.0.3;%PATH%
cd /d <path>\xiaozhi-fw
idf.py build
```

燒錄（**全分區**，連資產）：

```bat
idf.py -p COM4 flash
```

> ⚠️ 只燒 `xiaozhi.bin` 唔夠 —— AMOLED 字型／圖示喺 `generated_assets.bin`（0x800000 分區），
> 只燒 app 會見到「有聲冇畫面」或者字變豆腐。

驗證：
- build 尾要見 `BUILD_EXIT=0` 同 `Project build complete`
- flash 尾要見 `Hash of data verified` / `FLASH_EXIT=0`
- 板重啟後 server log 應出現一次 OTA 請求（證明固件跑得起，冇 boot loop）

## 6. 本專案對上游嘅改動（重點）

| 檔案 | 改動 | 原因 |
|---|---|---|
| `application.cc` | 監聽模式預設 `kListeningModeAutoStop`；`IsAwaitingReply()` 時間戳 | 本地 FunASR 係非串流，auto 模式最穩；時間戳用嚟驅動「思考中」表情 |
| `audio/audio_service.*` | `ReadAudioData()` 計 RMS → `GetInputLevel()` | 畫面聲波柱要即時音量 |
| `boards/.../esp32-s3-touch-amoled-2.16.cc` | 自繪臉（眼／嘴／眨眼／聲波／思考亂跳） | 原生 UI 太「工程機」 |
| `ota.cc` | 攔截官方 `tenclass.net` / `xiaozhi.me`，強制用自己 OTA | 唔想塊板偷偷連去人哋 server |
| `esp_lvgl_port_touch.c` | 移除 `ESP_ERROR_CHECK` | CST9217 偶發 I²C 錯誤會 abort() 重啟 |
| `config.json` | 鎖死喚醒詞／OTA／TLS | 見上 |

（本 repo 只文件化，唔包含整份上游源碼；要源碼請 clone 上游再按上表改。）

## 7. 常見固件問題

| 症狀 | 原因 | 處理 |
|---|---|---|
| 開機白屏／黑屏但有聲 | 冇燒 `generated_assets.bin` | 用 `idf.py flash` 全燒 |
| 自己講嘢時自己插嘴 | AEC 未開 | `CONFIG_USE_DEVICE_AEC=y` |
| 隨機重啟 | 觸控 I²C 錯誤 abort | 移除 `ESP_ERROR_CHECK`（見上） |
| 記憶體不足（ENOMEM） | PSRAM 未開或 assets 太大 | 開 PSRAM、縮細字型 |
| 連咗去唔識嘅 server | NVS 殘留官方 OTA URL | 清 NVS 或加 OTA 攔截 |
