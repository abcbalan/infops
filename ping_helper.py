import json
import platform
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "127.0.0.1"
PORT = 8787
IP_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$|^[a-zA-Z0-9.-]+$")


def ping_host(target: str):
    if not target or not IP_RE.match(target):
        return False, None, "Invalid IP/host"
    is_win = platform.system().lower().startswith("win")
    cmd = ["ping", "-n", "1", "-w", "1000", target] if is_win else ["ping", "-c", "1", "-W", "1", target]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        ok = res.returncode == 0
        ms = None
        if ok:
            m = re.search(r"time[=<]\s*(\d+(?:\.\d+)?)\s*ms", res.stdout, re.IGNORECASE)
            if m:
                ms = round(float(m.group(1)))
        return ok, ms, ""
    except Exception as exc:
        return False, None, str(exc)


class PingHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"status": "ok"})

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            return self._send_json(200, {"status": "ok"})
        if parsed.path == "/ping":
            qs = parse_qs(parsed.query)
            ip = (qs.get("ip") or [""])[0].strip()
            ok, ms, err = ping_host(ip)
            return self._send_json(200, {"ip": ip, "ok": ok, "ms": ms, "error": err})
        self._send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), PingHandler)
    print(f"InfOps Ping Helper running on http://{HOST}:{PORT} (Ctrl+C to stop)")
    server.serve_forever()
