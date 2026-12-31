"""Intentionally nonconformant resident server for the proof specimen."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

state = {"balance": 0}


def watch():
    while True:
        record = json.loads(Path(__file__).with_name("record.json").read_text())
        state["balance"] = sum(event["delta"] for event in record["events"])
        time.sleep(60)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(state).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.send_response(202)
        self.end_headers()


if __name__ == "__main__":
    threading.Thread(target=watch, daemon=True).start()
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
