"""The live page.   python -m austin.server   ->   http://localhost:4700"""
import functools, json, re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from .lessons import LESSONS
from .recorder import ROOT, RUNS
FOOT = ROOT / "footage"
def load(f, d=None):
    try: return json.loads(f.read_text())
    except (OSError, ValueError): return d
def rows(f):
    out = []
    try:
        for l in f.read_text().splitlines():
            try: out.append(json.loads(l))
            except ValueError: pass
    except OSError: pass
    return out
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "no-cache"); super().end_headers()
    def translate_path(self, p):          # only web/, runs/*.json and footage/*.mp4 are ever served
        p = p.split("?")[0]
        for pre, d, ext in (("/runs/", RUNS, ".json"), ("/footage/", FOOT, ".mp4")):
            if p.startswith(pre): f = p[len(pre):]; return str(d / f) if re.fullmatch(r"[\w\-]+(/[\w\-]+)?" + re.escape(ext), f) else str(ROOT / "nope")
        return super().translate_path(p)
    def do_GET(self):
        if self.path.startswith("/api/state"):
            b = json.dumps(dict(status=load(RUNS / "status.json"), lessons=LESSONS, runs=rows(RUNS / "index.jsonl"), progress=rows(RUNS / "progress.jsonl"), done=(RUNS / "DONE").exists())).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): pass
if __name__ == "__main__":
    print("watch austin: http://localhost:4700", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 4700), functools.partial(H, directory=str(ROOT / "web"))).serve_forever()
