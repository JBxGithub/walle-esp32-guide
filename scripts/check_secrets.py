# -*- coding: utf-8 -*-
"""commit 前掃一次：有冇把 key／token／私隱帶入 repo。

用法：
    python scripts/check_secrets.py .
    python scripts/check_secrets.py . --all      # 連被 .gitignore 嘅檔案都掃

退出碼：0 = 乾淨；1 = 有可疑命中（唔好 commit）
"""
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "build", "managed_components", "node_modules", "__pycache__", ".venv"}

# 只要出現就幾乎肯定係真秘密
HARD_PATTERNS = [
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key"),
    (r"AQ\.[A-Za-z0-9_\-]{20,}", "Google OAuth-ish key"),
    (r"sk-[A-Za-z0-9]{20,}", "OpenAI-style key"),
    (r"gh[pousr]_[A-Za-z0-9]{20,}", "GitHub token"),
    (r"xox[baprs]-[0-9A-Za-z\-]{10,}", "Slack token"),
    (r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", "private key block"),
    (r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}", "JWT"),
]

# 語境式：見到 key 名 + 一串值
SOFT_PATTERNS = [
    (r"(?i)(api[_-]?key|token|secret|password|passwd|pwd)\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{16,})",
     "assignment with long value"),
]

# 私隱（唔一定係 secret，但唔應該入 public repo）
PRIVACY_PATTERNS = [
    (r"C:\\\\?Users\\\\?(?!<you>)([A-Za-z0-9._\-]+)", "Windows 真實用戶名路徑"),
    (r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b(?!.*AA:BB:CC)", "MAC 位址"),
    (r"\b192\.168\.\d{1,3}\.\d{1,3}\b", "LAN IP"),
    (r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "內網 IP"),
    (r"[\w.\-]+@(?:gmail|outlook|hotmail|yahoo)\.[a-z.]+", "真實 email"),
    (r"(?i)\.(?:duckdns|trycloudflare|ngrok)\.", "臨時隧道域名"),
    # 想連自己嘅域名都攔：喺下面加一條，例如 (r"(?i)yourdomain\.com", "你的域名"),
]

TEXT_EXT = {".md", ".py", ".json", ".yaml", ".yml", ".txt", ".bat", ".sh", ".jsonc", ".example", ".template"}


def scan_file(path: Path):
    hits = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return hits
    for pattern, label in HARD_PATTERNS + SOFT_PATTERNS + PRIVACY_PATTERNS:
        for m in re.finditer(pattern, text):
            matched = m.group(0)
            # 放行明顯係 placeholder 嘅值（<...>、AA:BB:CC:DD:EE:FF、you@example.com ...）
            if "<" in matched or matched in {"AA:BB:CC:DD:EE:FF"}:
                continue
            if "example.com" in matched or "your-" in matched:
                continue
            line_no = text[: m.start()].count("\n") + 1
            snippet = text[m.start(): m.start() + 60].replace("\n", " ")
            hits.append((path, line_no, label, snippet))
    return hits


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    all_files = len(sys.argv) > 2 and "--all" in sys.argv[2:]
    total = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(root)
        if not all_files and any(rel.match(p) for p in (".gitignore",)):
            pass
        if path.suffix.lower() not in TEXT_EXT and path.name not in {"Dockerfile", ".gitignore"}:
            continue
        for f, line, label, snippet in scan_file(path):
            total += 1
            print(f"{f.relative_to(root)}:{line}  [{label}]  {snippet}")

    if total:
        print(f"\n✗ 有 {total} 個可疑命中 —— 唔好 commit，先清乾淨。")
        return 1
    print("✓ 掃描完成，冇發現 key／token／私隱。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
