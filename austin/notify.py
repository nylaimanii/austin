"""Texts nyla on telegram, and always writes it down in runs/alerts.jsonl. keys go in .env (never on github):
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=..."""
import json, os, time, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("AUSTIN_RUNS", ROOT / "runs"))


def tell(text):
    """short and funny. 15 words max"""
    RUNS.mkdir(exist_ok=True); print("(text)", text, flush=True)
    with open(RUNS / "alerts.jsonl", "a") as f: f.write(json.dumps(dict(t=time.time(), text=text)) + "\n")
    e = {}
    if (ROOT / ".env").exists(): e = dict(l.strip().split("=", 1) for l in (ROOT / ".env").read_text().splitlines() if "=" in l and not l.startswith("#"))
    tok, chat = (e.get(k, "").strip("\"' ") for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"))
    if not (tok and chat) or "AUSTIN_RUNS" in os.environ: return False
    try: urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", urllib.parse.urlencode(dict(chat_id=chat, text=text)).encode(), timeout=10); return True
    except Exception as x: print("couldn't text:", type(x).__name__, flush=True); return False


if __name__ == "__main__":
    import sys; print("sent" if tell(" ".join(sys.argv[1:]) or "austin says hi.") else "not sent, check .env")
