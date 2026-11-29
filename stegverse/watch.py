"""The watch — a general StegVerse SDK capability.

A watch stands at a boundary over a subject ledger and recognizes
relative change. Its recognition is ledgered as a watch_event in the
watch's own event ledger, bound to the transition that triggered it:
the event is the recognition, produced when the change happens, not a
description composed later. Over an unmoved head the watch is silent —
it emits nothing, because there is nothing to recognize.

This is one of the ecosystem's proof surfaces: in a state-transition
system, "what changed" stands as evidence only where a watch event
records the delta — the exact entries, their kinds, their hashes, and
the anchors they move between — replayable against the subject ledger.

Grammar (the same grammar the KV Assistant resident carries internally
at GEN 02; the resident converges onto this module at its next
generation):

  event = {kind: "watch_event", side: "watch", ts, trigger,
           from_anchor, to_anchor,
           delta_seqs: [...], delta_kinds: [...], delta_hashes: [...]}

  - The delta domain excludes watch_event entries themselves
    (a watch never recognizes its own recognition — no regress).
  - The pointer rests at the last recognized position; on load it is
    restored from the event ledger, or baselined at the subject head
    when no event exists yet (history before the watch stood is not
    a delta).
  - recognize() is driven by transitions, never by a clock: the caller
    invokes it as part of completing a transition, with that
    transition's head as the trigger.

The watch works over any subject whose entries carry seq/hash/kind —
the ecosystem Chain, or any equivalent ledger — and writes into any
sink with append(entry) -> entry (a Chain, or a plain list via
ListSink). Stdlib only.
"""
import json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")
WATCH_KIND = "watch_event"


def _now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def _canon_hash(entry_without_hash):
    blob = json.dumps(entry_without_hash, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False).encode()
    import hashlib
    return hashlib.sha256(blob).hexdigest()


def _load_chain_class():
    """The ecosystem chain grammar, loaded from the component beside
    this module (stegverse/kv_assistant/chain.py) by path, so the watch
    carries no package-init side effects."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "kv_assistant", "chain.py")
    spec = importlib.util.spec_from_file_location("stegverse_watch_chain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Chain


class ListSink:
    """An append sink over a plain list (for ledgers that are not Chain
    files). Entries are stamped with seq/prev_hash/hash using the
    ecosystem canon, so a ListSink ledger verifies the same way."""

    def __init__(self, entries):
        self.entries = entries

    def append(self, entry):
        e = dict(entry)
        e["seq"] = len(self.entries) + 1
        e["prev_hash"] = self.entries[-1]["hash"] if self.entries else "GENESIS"
        e["hash"] = _canon_hash({k: v for k, v in e.items() if k != "hash"})
        self.entries.append(e)
        return e


class Watch:
    def __init__(self, subject_entries, sink, exclude_kinds=(WATCH_KIND,)):
        """subject_entries: callable returning the subject's entry list.
        sink: object with .entries (list) and .append(entry) -> entry."""
        self._subject = subject_entries
        self.sink = sink
        self.exclude = set(exclude_kinds)
        self._seq = 0
        self._anchor = "GENESIS"
        seen = False
        for e in sink.entries:
            if e.get("kind") == WATCH_KIND:
                seen = True
                if e.get("delta_seqs"):
                    self._seq = max(e["delta_seqs"])
                self._anchor = e["to_anchor"]
        if not seen:
            entries = self._subject()
            if entries:
                self._seq = entries[-1]["seq"]
                self._anchor = entries[-1]["hash"]

    # ------------------------------------------------------------- core --
    def recognize(self, trigger):
        """Recognize the relative change since the last event and ledger
        the recognition as the event. Returns the event, or None when
        the head has not moved in the delta domain."""
        entries = self._subject()
        delta = [e for e in entries
                 if e["seq"] > self._seq and e.get("kind") not in self.exclude]
        if not delta:
            return None
        ev = self.sink.append({
            "kind": WATCH_KIND, "side": "watch", "ts": _now(),
            "trigger": trigger,
            "from_anchor": self._anchor,
            "to_anchor": entries[-1]["hash"],
            "delta_seqs": [e["seq"] for e in delta],
            "delta_kinds": [e["kind"] for e in delta],
            "delta_hashes": [e["hash"] for e in delta]})
        self._seq = max(e["seq"] for e in delta)
        self._anchor = ev["to_anchor"]
        return ev

    def status(self):
        return {"recognized_through_seq": self._seq,
                "recognized_anchor": self._anchor,
                "events": sum(1 for e in self.sink.entries
                              if e.get("kind") == WATCH_KIND),
                "subject_head": (self._subject() or [{}])[-1].get("hash")}

    # -------------------------------------------------------- factories --
    @classmethod
    def over_chain_files(cls, subject_path, watch_path):
        """Stand a watch over a Chain file, events ledgered to a second
        Chain file. Both are the ecosystem chain grammar."""
        Chain = _load_chain_class()
        sink = Chain(watch_path)
        # The subject is re-read at every recognition: state is read at
        # query time, and other writers append to the subject file
        # between this watch's recognitions.
        return cls(lambda: Chain(subject_path).entries, sink)


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="stegverse-watch")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("recognize", "status"):
        px = sub.add_parser(name)
        px.add_argument("--subject", required=True)
        px.add_argument("--ledger", required=True)
        if name == "recognize":
            px.add_argument("--trigger", required=True)
    args = p.parse_args(argv)
    w = Watch.over_chain_files(args.subject, args.ledger)
    if args.cmd == "recognize":
        ev = w.recognize(args.trigger)
        print(json.dumps({"event": ev} if ev else {"event": None}, indent=2))
        return 0
    print(json.dumps(w.status(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
