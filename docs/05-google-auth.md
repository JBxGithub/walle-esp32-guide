# 05 — Google 授權（令 Walle 睇到 Gmail／Calendar）

Walle 本身唔識 Google。做法係俾佢一件「工具」：`gog` CLI —— 用你嘅 Google 帳號授權一次，
之後佢就可以代你查 Gmail、Calendar、Drive、YouTube 等（可以逐項限制權限）。

> ⚠️ 呢步等於把你的 Google 資料讀取權限交給呢部機上面嘅程式。
> 只喺你自己控制嘅電腦做；唔好喺共用／租用機器做。

## 1. 安裝 gog CLI

```bash
# 方法一：官方安裝腳本（macOS/Linux）
curl -fsSL https://raw.githubusercontent.com/<gog-repo>/install.sh | sh

# 方法二：Windows 直接下載 binary，放喺例如
#   C:\Users\<you>\AppData\Local\gogcli\gog.exe
```

驗證：

```bash
gog --help
gog auth status --account you@example.com
```

## 2. 建立 Google Cloud OAuth client（第一次）

1. 去 `https://console.cloud.google.com/`
2. 新建（或選）project → **APIs & Services → Library**
   開啟你要嘅 API：
   - Gmail API
   - Google Calendar API
   - （可選）Drive API、Tasks API、YouTube Data API
3. **APIs & Services → OAuth consent screen**
   - User type：**External**（個人 Gmail 只可以 External）
   - 填 App name、support email
   - Scopes：至少 `gmail.modify`、`calendar`、`userinfo.email`
   - **Test users**：加你自己個 Gmail（未 publish 時只有 test user 用得）
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**
   - Application type：**Desktop app**
   - 下載 JSON → 放去 `C:\Users\<you>\AppData\Roaming\gogcli\credentials.json`

> `gog` 會用 `credentials.json` 嘅 client id/secret 去換你嘅 refresh token，
> token 存喺 keyring（Windows 用 file backend）。

## 3. 授權（有 GUI）

```bash
gog auth manage
```

- 會開瀏覽器 → 本地帳戶管理頁（例如 `http://127.0.0.1:<port>`）
- 按 **Add Another Account** → 選你個 Google 帳號
- Google 會要求 **passkey / 2FA 確認** → 呢步一定要你本人做
- 逐個 scope 按 **Allow**
- 見到 **「You're connected」** 就成功，可以關窗

驗證：

```bash
gog gmail search "newer_than:7d" --max 3 --json --account you@example.com
gog calendar events primary --from 2026-01-01 --to 2026-01-08 --json
```

## 4. 接去 Walle（MCP 工具）

`data/.mcp_server_settings.json` 加入你自己的 MCP server（範例見
`examples/mcp_server_settings.example.json`），工具內部呼叫 `gog`：

```python
subprocess.run([GOG, "gmail", "search", query, "--max", "5", "--json",
                "--account", ACCOUNT, "--no-input"], ...)
```

`config.yaml` 記得：

```yaml
tool_call_timeout: 60     # gog 有時要 2-5 秒，留 buffer
Intent:
  function_call:
    functions: [..., check_gmail, read_gmail, check_google_calendar]
```

重啟 server，然後同 Walle 講：「幫我睇下 Gmail 有冇新郵件」。

## 5. 常見錯誤

| 錯誤 | 意思 | 處理 |
|---|---|---|
| `oauth2: "invalid_grant"` | refresh token 被撤銷／過期（改密碼、90 日未用、app 仍喺 testing） | 重做 `gog auth manage` |
| `access_denied` | 你喺 consent 畫面按咗取消，或帳號唔喺 test users | 加 test user 再試 |
| `invalid_client` | `credentials.json` 唔係 Desktop app 類型，或者 project 唔啱 | 重新下載 |
| `insufficientPermissions` | 授權時冇 tick 某個 scope | 重新授權並勾選 |
| 授權後即刻失效（每 7 日） | OAuth consent screen 仍喺 **Testing** | Publish app（個人用可 publish，唔需要驗證但會有 warning） |

> **實測教訓**：`invalid_grant` 一出現，所有 Google 工具（Gmail／Calendar／Drive）**一齊死**，
> 因為同一個 refresh token。症狀係「Walle 話查唔到」，但其實 server 冇問題。

## 6. 安全邊界

- `credentials.json` 同 token **絕對唔可以 commit**
- 用 `--gmail-no-send` 可以禁止 agent 幫你發信（推薦）
- 想更保守：consent screen 只勾 `gmail.readonly` + `calendar.readonly`
- 唔用時：`gog auth remove --account you@example.com` 即刻撤銷本地 token
  （真正撤銷建議去 `https://myaccount.google.com/permissions` 移除該 app）
