# 01 — 硬件

## 1. 板子

本專案用 **Waveshare ESP32-S3-Touch-AMOLED-2.16**（480×480 方形 AMOLED）。

| 項目 | 規格 |
|---|---|
| MCU | ESP32-S3（雙核 Xtensa LX7，240MHz） |
| Flash | 16MB |
| PSRAM | 8MB（本固件需要，LVGL 雙緩衝 + 音頻隊列） |
| 顯示 | CO5300 AMOLED，480×480，QSPI |
| 觸控 | CST9217（I²C） |
| 音頻 Codec | ES8311（喇叭 DAC）＋ ES7210（雙麥 ADC） |
| 電源管理 | AXP2101（I²C，支援電池充電／電量） |
| IO 擴展 | TCA9554（I²C，控制 touch reset 等） |
| 喇叭／麥 | 板載 |

同系列其他尺寸（1.8"、1.43" 圓形等）**腳位唔同**，唔可以直接套本 repo 嘅 board 設定。

## 2. 腳位（本板 `config.h`）

| 功能 | GPIO |
|---|---|
| AMOLED CS | 12 |
| AMOLED PCLK | 38 |
| AMOLED D0–D3 | 4, 5, 6, 7 |
| AMOLED RST | 39 |
| Touch RST | 40 |
| Touch INT | 11 |
| I²C SDA / SCL | 15 / 14 |
| I²S MCLK | 42 |
| I²S WS (LRCK) | 45 |
| I²S BCLK | 9 |
| I²S DIN（麥） | 10 |
| I²S DOUT（喇叭） | 8 |
| 喇叭 PA enable | 46 |
| BOOT 鍵 | GPIO0 |

> 音頻採樣率 24kHz、硬體 AEC（`AUDIO_INPUT_REFERENCE=true`）。
> **一定要開 device-side AEC**，否則自己把聲會被當成指令（會不停打斷自己）。

## 3. 供電與散熱

- USB-C 供電 5V/1A 足夠；開 AMOLED 全白 + 喇叭大聲約 0.6–0.8A。
- 板背貼散熱貼；AMOLED 長期全亮會微暖，正常。
- 想長開：用 USB 火牛 + 關掉省電（或用 `PowerSaveLevel::PERFORMANCE`，本專案預設）。

## 4. 其他硬件（可選）

| 用途 | 建議 |
|---|---|
| 外殼 | 3D 打印斜台座（螢幕仰角 15–20° 最易睇） |
| 收音 | 板載雙麥已夠；想遠場（>3m）加 USB 麥克風陣列，但要改 ASR 輸入 |
| 燈 | 板載單 RGB LED 已用作狀態提示 |

## 5. 買板注意

- 認明係 **ESP32-S3**（唔係 C3/C6/P4，PSRAM 同雙核都唔夠）。
- 一定要 **16MB flash**，因為要放 AMOLED 資產（`generated_assets.bin` 近 3MB）＋ OTA 雙分區。
- 淘寶／AliExpress 有同型號但 flash 8MB 版本，燒到一半會失敗。
