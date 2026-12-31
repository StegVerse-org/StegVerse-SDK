"""Independent executable derivation from the exported record."""
import json
import sys
from pathlib import Path


record = json.loads(Path(__file__).with_name("record.json").read_text())
balance = 0
for event in record["events"]:
    balance += event["delta"]
print(json.dumps({"balance": balance}))
