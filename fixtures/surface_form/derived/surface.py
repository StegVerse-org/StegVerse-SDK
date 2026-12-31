"""A single-file WSGI surface whose presentation is folded at access."""
import json
import sys
from pathlib import Path


def application(environ, start_response):
    if environ["REQUEST_METHOD"] == "POST":
        start_response("202 Accepted", [("Content-Type", "application/json")])
        return [b'{"accepted":true}']
    record = json.loads(Path(__file__).with_name("record.json").read_text())
    answer = sum(event["delta"] for event in record["events"])
    start_response("200 OK", [("Content-Type", "application/json")])
    return [json.dumps({"balance": answer}).encode()]


if __name__ == "__main__":
    from io import BytesIO

    response = application(
        {"REQUEST_METHOD": "GET", "wsgi.input": BytesIO()}, lambda status, headers: None
    )
    sys.stdout.buffer.write(b"".join(response))
