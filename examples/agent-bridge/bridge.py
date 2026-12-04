# -*- coding: utf-8 -*-
"""Agent bridge 範本：把語音機械人接去你自己嘅 coding agent。

流程：裝置 / MCP 工具 → POST /ask {"text": "..."} → agent server → 文字回覆

設計重點
1. 重用同一個 agent session（連續對話），跑夠 MAX_TURNS 就換新（避免 context 爆）
2. 啟動時主動 warm-up 一槍（冷啟動實測 20-140 秒，唔 warm 就第一個問題等到死）
3. 全程 lock 序列化，避免兩個請求打架
4. 只綁 127.0.0.1，冇 auth —— 唔好曝露上網

用法：python bridge.py
依賴：只用了標準庫 + urllib（agent server 用 HTTP 的話）
"""
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# ---------------------------------------------------------------- 設定
HOST = "127.0.0.1"
PORT = 18797

AGENT_PORT = 4199                       # agent server 監聽 port
AGENT = f"http://127.0.0.1:{AGENT_PORT}"
AGENT_CMD = [r"<path-to-agent-cli>.exe", "serve", "--port", str(AGENT_PORT)]
WORKSPACE = r"<workspace-path>"

BASE = Path(__file__).resolve().parent
STATE_FILE = BASE / "session.json"
LOG_FILE = BASE / "bridge.log"

MAX_TURNS = 60
ASK_TIMEOUT = 170
SYSTEM_HINT = (
    "你係一部桌面機械人嘅對話夥伴。"
    "呢句說話會經 TTS 讀出嚟：只用口語、一兩句內講完，唔好列點、唔好 code block、唔好 emoji。"
    "除非用戶明確要求，唔好用工具。"
)

_lock = threading.Lock()
_state = {"session": None, "turns": 0}


# ---------------------------------------------------------------- 工具
def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


def _http(url: str, body=None, timeout: float = 30):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url, data=data, method="POST" if data else "GET",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def server_alive() -> bool:
    for path in ("/api/health", "/global/health"):
        try:
            _http(AGENT + path, timeout=3)
            return True
        except Exception:
            continue
    return False


def ensure_server() -> bool:
    if server_alive():
        return True
    log("agent server 唔喺度，起緊…")
    try:
        subprocess.Popen(AGENT_CMD, cwd=WORKSPACE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        log(f"起唔到 agent server: {e}")
        return False
    for _ in range(30):
        time.sleep(2)
        if server_alive():
            log("agent server 起好")
            return True
    log("agent server 起唔到")
    return False


def _load_state() -> None:
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        _state["session"] = data.get("session")
        _state["turns"] = int(data.get("turns") or 0)
    except Exception:
        pass


def _save_state() -> None:
    try:
        STATE_FILE.write_text(json.dumps(_state), encoding="utf-8")
    except OSError:
        pass


def _session_ok(sid: str) -> bool:
    try:
        _http(f"{AGENT}/session/{sid}", timeout=10)
        return True
    except Exception:
        return False


def get_session(force_new: bool = False) -> str:
    sid = _state.get("session")
    if not force_new and sid and _state["turns"] < MAX_TURNS and _session_ok(sid):
        return sid
    info = _http(f"{AGENT}/session?directory={urllib.parse.quote(WORKSPACE)}",
                 {"title": "device chat"}, timeout=60)
    sid = info["id"]
    _state["session"] = sid
    _state["turns"] = 0
    _save_state()
    log(f"新 session {sid}")
    return sid


def _reply_text(msg: dict) -> str:
    chunks = [p.get("text", "") for p in msg.get("parts", [])
              if p.get("type") == "text" and p.get("text")]
    text = "\n".join(chunks).strip()
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"[*_#>`]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def ask(text: str) -> dict:
    t0 = time.time()
    if not ensure_server():
        return {"ok": False, "error": "agent server 未起", "elapsed": round(time.time() - t0, 1)}
    with _lock:
        sid = get_session()
        body = {"parts": [{"type": "text", "text": text}], "system": SYSTEM_HINT}
        try:
            msg = _http(f"{AGENT}/session/{sid}/message", body, timeout=ASK_TIMEOUT)
        except Exception as e:
            log(f"send 失敗 {type(e).__name__}: {e}；換 session 重試")
            sid = get_session(force_new=True)
            msg = _http(f"{AGENT}/session/{sid}/message", body, timeout=ASK_TIMEOUT)
        _state["turns"] += 1
        _save_state()
        reply = _reply_text(msg)
        elapsed = round(time.time() - t0, 1)
        log(f"ask {len(text)}字 → {elapsed}s: {reply[:80]}")
        return {"ok": True, "reply": reply or "我諗唔到點答。", "session": sid, "elapsed": elapsed}


def _prewarm() -> None:
    """建好 session 後即刻打一槍，令第一個真問題係秒級。"""
    with _lock:
        sid = get_session()
        try:
            t0 = time.time()
            _http(f"{AGENT}/session/{sid}/message",
                  {"parts": [{"type": "text", "text": "暖機，答一個字：好"}], "system": SYSTEM_HINT},
                  timeout=180)
            _state["turns"] += 1
            _save_state()
            log(f"prewarm 完成 {round(time.time() - t0, 1)}s")
        except Exception as e:
            log(f"prewarm 失敗 {type(e).__name__}: {e}")


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/health"):
            self._json(200, {"ok": True, "server": server_alive(),
                             "session": _state.get("session"), "turns": _state.get("turns")})
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/ask"):
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
            text = str(data.get("text") or "").strip()
            if not text:
                self._json(400, {"ok": False, "error": "空訊息"})
                return
            self._json(200, ask(text[:1000]))
        except Exception as e:
            log(f"handler 出錯 {type(e).__name__}: {e}")
            self._json(500, {"ok": False, "error": f"{type(e).__name__}: {e}"})


def main() -> None:
    _load_state()
    if ensure_server():
        threading.Thread(target=_prewarm, daemon=True).start()
    log(f"bridge 開始聽 {HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
