"""Client web local qui agrège les jeux gratuits / promos 100% de toutes les plateformes."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import free_games_monitor as monitor

BASE_DIR = Path(__file__).parent
CACHE = {"data": None, "fetched_at": 0}
CACHE_TTL = 300


def aggregate():
    now = time.time()
    if CACHE["data"] and now - CACHE["fetched_at"] < CACHE_TTL:
        return CACHE["data"]
    offers, errors = [], []
    for name, fn in [("Epic", monitor.fetch_epic), ("Steam", monitor.fetch_steam), ("GOG", monitor.fetch_gog), ("GamerPower", monitor.fetch_gamerpower)]:
        try:
            result = fn()
            offers.extend(result[0] if name == "Steam" else result)
        except Exception as e:
            errors.append(f"{name}: {e}")
    offers.sort(key=lambda o: (o.get("end") or "9999", o["platform"]))
    CACHE["data"] = {"offers": offers, "errors": errors, "fetched_at": time.strftime("%H:%M:%S")}
    CACHE["fetched_at"] = now
    return CACHE["data"]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path.startswith("/api/free"):
            self._send(200, json.dumps(aggregate(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif self.path.startswith("/api/refresh"):
            CACHE["fetched_at"] = 0
            self._send(200, json.dumps(aggregate(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        else:
            path = self.path.split("?")[0].lstrip("/") or "dashboard.html"
            if path == "favicon.ico":
                path = "icon-192.png"
            target = (BASE_DIR / path).resolve()
            if str(target).startswith(str(BASE_DIR)) and target.is_file():
                ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                         ".webmanifest": "application/manifest+json", ".png": "image/png"}.get(target.suffix, "application/octet-stream")
                self._send(200, target.read_bytes(), ctype)
            else:
                self._send(200, (BASE_DIR / "dashboard.html").read_bytes())


def local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


def main():
    port = 8765
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    ip = local_ip()
    print(f"Client ouvert sur http://127.0.0.1:{port}" + (f"  et  http://{ip}:{port}" if ip else "") + " (Ctrl+C pour quitter)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
