# 07 — 自訂表情（臉）

Walle 塊面唔係用上游內建 UI，係喺 board 檔入面用 LVGL 由零畫出嚟。

## 1. 檔案

```
main/boards/waveshare/esp32-s3-touch-amoled-2.16/esp32-s3-touch-amoled-2.16.cc
  └─ class CustomLcdDisplay : public SpiLcdDisplay
       ├─ SetupUI()        建立 canvas / 眼 / 瞼 / 腮紅 / 嘴 / 聲波柱
       └─ StepAnimation()  30fps：眨眼 → 狀態 → 視線 → 幾何 → 聲波
```

## 2. 座標系（重要）

屏幕係 **旋轉 90°** 安裝，所以邏輯座標同物理像素唔同：

```cpp
// SetCenteredBox(obj, cx, cy, w, h)
// 邏輯 (cx, cy) → 物理 (cy, 480-cx)，尺寸 (w,h) → (h,w)
```

即係話：你照「眼睛望落去嘅方向」寫座標就得，helper 會轉。
眼睛中心 `(148, 200)` / `(332, 200)`，嘴 `(240, 298)`，底部聲波基線 `y=446`。

## 3. 表情狀態

| 狀態 | 觸發 | 外觀 |
|---|---|---|
| `kNeutral` | 待機 | 30px 圓眼、慢眨眼、慢望 |
| `kListening` | 裝置喺 `kDeviceStateListening` | **大眼 60px + 微瞇 22% + 底部聲波柱** |
| `kThinking` | `Application::IsAwaitingReply()`（講完、等回覆） | **大眼 62px + 眼球不規則亂跳**，冇瞇冇點 |
| `kSpeaking` | `kDeviceStateSpeaking` | 嘴形跟隨開合（lip-sync 假動作） |
| `kHappy/kLaughing/kLoving` | 伺服器送 `emotion` | 彎月眼 + 腮紅 |
| `kSad/kAngry/kSurprised/kSleepy/…` | 同上 | 各種幾何變化 |

### 「等回覆」點知？

伺服器由收到你最後一句，到出第一句 TTS，可能 3–40 秒（call 工具就更加久）。
`application.cc` 喺送 `StopListening` 時記一個時間戳：

```cpp
awaiting_reply_since_us_ = esp_timer_get_time();

bool Application::IsAwaitingReply() const {
    if (state_machine_.GetState() != kDeviceStateIdle) return false;
    return (esp_timer_get_time() - awaiting_reply_since_us_) < 120LL * 1000 * 1000;
}
```

咁就唔會「聽完唔講嘢」都扮思考。

## 4. 聲波柱（聽緊）

音量源頭喺 `audio_service.cc`：

```cpp
int rms = sqrt(sum_sq / n);
level = rms * 100 / 2500;      // 2500 細啲 = 反應大啲
// 上升快（70%）、下跌慢（15%）
```

畫面側（5 條圓角柱）：

| 參數 | 值 | 效果 |
|---|---|---|
| 柱數 | 5 | |
| 柱寬 / 間距 | 8px / 22px | |
| 高度 | `8 + level * 1.0 * gain[i] * wobble`，上限 **104px** | |
| gain | `0.55, 0.80, 1.00, 0.80, 0.55` | 中間最高，兩邊漸細 |
| 靜音 | 仍留 8px 幼線 | 「有線＝聽緊」 |

## 5. 思考時眼球亂跳

```cpp
if (tick_ >= next_saccade_tick_) {
    gaze_tx_ = rand(-26, +26);
    gaze_ty_ = rand(-24, +10);
    next_saccade_tick_ = tick_ + 4 + rand(25);   // 0.13 - 0.97 秒
}
gaze_k = 0.60f;   // 追隨系數，大 = 眼珠一彈即到
```

調法：
- 想更急：`4 + rand(25)` → `2 + rand(12)`
- 想更誇張：`±26` → `±40`（太大會離開眼眶，靠自己試）

## 6. 眨眼

```cpp
static const float kBlinkCurve[] = {0.75, 0.32, 0.10, 0.08, 0.45, 0.85, 1.0};  // 7 段 ≈ 0.23s
```

5 段（0.17s）太快，睇落似 flicker／壞掉；7 段就似真眨眼。

## 7. 改完點 build

```bat
idf.py build
idf.py -p COM4 flash
```

驗證（睇唔到畫面都可以做）：
- `BUILD_EXIT=0`
- flash 完 `Hash of data verified`
- server log 下一次有 OTA 請求 = 板跑得起
- **外觀一定要人眼驗**：機器驗證唔到「靚唔靚」

## 8. 踩過嘅坑

| 坑 | 症狀 | 解法 |
|---|---|---|
| 用 `thinking`／`listening` 喺宣告之前 | `error: 'thinking' was not declared` | 相關計算搬去 `active` 決定之後 |
| 眨眼太快 | 似畫面 flicker／壞 | 曲線加長到 7 段 |
| 隨機微眯太頻密 | 眼睛不停跳，似 bug | 刪掉隨機，改「有目標嘅持續微瞇」 |
| 眼球正弦大擺動 | 「唔知做緊咩」 | 改成「望定一個方向 + 隔幾秒換」或「短間隔亂跳」 |
| 只燒 app 分區 | 字變豆腐／黑屏 | `idf.py flash` 全燒 |
