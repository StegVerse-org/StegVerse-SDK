"""Failure specimen F-04: a fork from concurrent writers.

The failure, the detection and the remediation in miniature:

- UnguardedWriter is the failure, reproduced: it appends from the head
  it holds in memory and never looks at the file again. Two of them on
  one file write two children of one parent, and every hash recomputes.
- linear_replay is what a top-to-bottom reader sees: the first line
  whose link does not point at the line before it, and nothing more.
- find_forks is the detection: it follows prev links, not line order,
  and names every parent with more than one child and each branch.
- index_gaps shows why the stored index is not the test: the index
  stands outside the hash, and it can jump where no fork stands.
- GuardedWriter is the remediation at the writer: under the lock it
  compares its head with the file before it appends, moves to the
  file's head when they disagree, and refuses when the file is behind
  its own head or the last line is torn.

RECORD_A and RECORD_B are the public record: lines 444 to 448 and 884
to 888 of the 8374 endpoint's receipt chain, links and stored indexes
only, as published in StegVerse-Labs/Site under chain8374/projection.
No key material, no network, no writes to any chain.
"""
import hashlib
import json
import threading

GENESIS = "GENESIS"

RECORD_A = (
    {"line": 444, "i": 444, "pair": None,
     "prev": "cd18efd64d77c7ca3c995be43f8fd8a4355b6f66312e7e1dfdd106869a9dfa9b",
     "hash": "73544aeea804bc3c74436579485776e49dcebad945835ac51c2fa5ccc9746796"},
    {"line": 445, "i": 445, "pair": "PAIR-000123",
     "prev": "73544aeea804bc3c74436579485776e49dcebad945835ac51c2fa5ccc9746796",
     "hash": "622be203a8cd58f918704af4168431bcd5fe9b21e88b300503f6205f6b52a54a"},
    {"line": 446, "i": 446, "pair": "PAIR-000123",
     "prev": "622be203a8cd58f918704af4168431bcd5fe9b21e88b300503f6205f6b52a54a",
     "hash": "40ba6b4344a6570c0432a2f11ebc50506370d662abdff22e304abd1a676221f0"},
    {"line": 447, "i": 445, "pair": "PAIR-000123",
     "prev": "73544aeea804bc3c74436579485776e49dcebad945835ac51c2fa5ccc9746796",
     "hash": "8ffd27ca02e8bc019b6b78a3e6f675ed8312ddaff159034cdc843da28909f918"},
    {"line": 448, "i": 446, "pair": "PAIR-000123",
     "prev": "8ffd27ca02e8bc019b6b78a3e6f675ed8312ddaff159034cdc843da28909f918",
     "hash": "0a5cf56f33890880557dcf0a2280a5e8a1eca2afa19034a723831a3f9eac6ae3"},
)
RECORD_B = (
    {"line": 884, "i": 882, "pair": "PAIR-000307",
     "prev": "9996a1e0dba0c71795c79b50c04d81c92988f3a2f56759dfa42d58f79f5cdf1a",
     "hash": "07f322c1781f1942e7e34d1753d734f908bcbf77ff9ccd85723b83af5c79d0ec"},
    {"line": 885, "i": 883, "pair": "PAIR-000308",
     "prev": "07f322c1781f1942e7e34d1753d734f908bcbf77ff9ccd85723b83af5c79d0ec",
     "hash": "9de1b5de41d237f06507e4a8b8f1c1e9df399bed10f2e41890a5c15213131748"},
    {"line": 886, "i": 884, "pair": "PAIR-000308",
     "prev": "9de1b5de41d237f06507e4a8b8f1c1e9df399bed10f2e41890a5c15213131748",
     "hash": "474ec12257782548f29bff753068a8c7f4292d3e1473548fb9bcbb06c2362332"},
    {"line": 887, "i": 887, "pair": "PAIR-000309",
     "prev": "474ec12257782548f29bff753068a8c7f4292d3e1473548fb9bcbb06c2362332",
     "hash": "6ba795cd9d9c69ceb9cc7b2bb038ae4556921708622210e353ac23039fe4f49c"},
    {"line": 888, "i": 888, "pair": "PAIR-000309",
     "prev": "6ba795cd9d9c69ceb9cc7b2bb038ae4556921708622210e353ac23039fe4f49c",
     "hash": "3932de2428a00b02a31736eb120377eb543b012b54276562167fcd6e870fe07d"},
)


class Refused(Exception):
    """The guard declined to append. The message names the reason."""


def entry_hash(prev, content):
    line = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(prev.encode() + line.encode()).hexdigest()


class ChainFile:
    """An append-only file of entries, one JSON object per line."""

    def __init__(self):
        self.lines = []
        self.lock = threading.Lock()

    def entries(self):
        """Every whole line, in file order. A torn last line raises."""
        return [dict(json.loads(text), line=n) for n, text in enumerate(self.lines, 1)]


class UnguardedWriter:
    """The failure: the head is read once and trusted from then on."""

    def __init__(self, chain):
        self.chain = chain
        self._load()

    def _load(self):
        entries = self.chain.entries()
        self.count = len(entries)
        self.head = entries[-1]["hash"] if entries else GENESIS

    def append(self, content):
        with self.chain.lock:
            return self._write(content)

    def _write(self, content):
        entry = {"i": self.count + 1, "prev": self.head, "content": content,
                 "hash": entry_hash(self.head, content)}
        self.chain.lines.append(json.dumps(entry, sort_keys=True))
        self.count, self.head = entry["i"], entry["hash"]
        return entry


class GuardedWriter(UnguardedWriter):
    """The remediation: the file's head is checked before each append."""

    def append(self, content):
        with self.chain.lock:
            try:
                entries = self.chain.entries()
            except ValueError:
                raise Refused("TORN_TAIL")
            if len(entries) < self.count:
                raise Refused("FILE_BEHIND_CACHED_HEAD")
            self.count = len(entries)
            self.head = entries[-1]["hash"] if entries else GENESIS
            return self._write(content)


def hashes_recompute(entries):
    return all(e["hash"] == entry_hash(e["prev"], e["content"]) for e in entries)


def linear_replay(entries):
    """Read top to bottom. Returns MATCH, or the first broken link."""
    for before, entry in zip(entries, entries[1:]):
        if entry["prev"] != before["hash"]:
            return {"verdict": "BROKEN_LINK", "line": entry["line"]}
    return {"verdict": "MATCH"}


def find_forks(entries):
    """Every parent with more than one child, with each branch's lines."""
    children = {}
    for entry in entries:
        children.setdefault(entry["prev"], []).append(entry)

    def branch(entry):
        lines = [entry["line"]]
        while len(children.get(entry["hash"], ())) == 1:
            entry = children[entry["hash"]][0]
            lines.append(entry["line"])
        return lines

    line_of = {e["hash"]: e["line"] for e in entries}
    return [{"parent_line": line_of.get(parent), "branches": [branch(e) for e in kids]}
            for parent, kids in children.items() if len(kids) > 1]


def index_gaps(entries):
    """Lines whose stored index does not follow the one before it."""
    return [e["line"] for before, e in zip(entries, entries[1:]) if e["i"] != before["i"] + 1]
