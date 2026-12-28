"""Failure specimen F-01: silent truncation at the write.

The failure, the detection and the remediation in miniature:

- TruncatingWriter is the failure, reproduced: it keeps the first
  LIMIT characters of a label and discards the rest, with no error,
  no marker and no receipt. The entry it writes hashes and chains
  like any other.
- detect_cut is the detection: it sets the written label beside the
  label a twin entry carries for the same digest. It needs the twin.
  Without one it answers NO_TWIN and claims nothing.
- indications is what the truncated record offers on its own: labels
  sitting exactly at the longest length on the chain, and labels that
  stop inside a word. These are graded INDICATION, never a verdict.
- FullWriter is the remediation at the writer; mapping is the
  remediation for what was already filed: it gives the full text
  where a twin holds it and names what cannot be recovered.

The label texts below are the public record: StegVerse anchor chain
entries 324, 326, 304 and 11 and DCAC entries 30 and 31, as published
in StegVerse-Labs/Site under recheck/projection. No key material, no
network, no chain writes.
"""
import hashlib
import json

LIMIT = 200
GENESIS = "0" * 64

AC_324 = (
    "WAVE-2 UNIFIED CLOSE: ethereum rail at its 5-entry head "
    "after the per-rail key designation (assessment cure F13); "
    "carries the v2 PQ successor manifest for the designated keys"
    " as segment.manifest_sha25"
)
DCAC_30 = (
    "WAVE-2 UNIFIED CLOSE: ethereum rail at its 5-entry head "
    "after the per-rail key designation (assessment cure F13); "
    "carries the v2 PQ successor manifest for the designated keys"
    " as segment.manifest_sha256; span in entries"
)
AC_326 = (
    "WAVE-2 UNIFIED CLOSE: polygon rail at its 5-entry head after"
    " the per-rail key designation (assessment cure F13); carries"
    " the v2 PQ successor manifest for the designated keys as "
    "segment.manifest_sha256; span in entries"
)
DCAC_31 = (
    "WAVE-2 UNIFIED CLOSE: polygon rail at its 5-entry head after"
    " the per-rail key designation (assessment cure F13); carries"
    " the v2 PQ successor manifest for the designated keys as "
    "segment.manifest_sha256; span in entries"
)
AC_304 = (
    "StegLearn site chain head at entry 266: sixty lessons placed"
    " live (Placement 03, 2026-12-19) - the book-matched "
    "Companion lessons, the reader-book gap lessons, and anchor "
    "lessons A1-A8, on the StegLea"
)
AC_11 = (
    "ADDITIVE CORRECTION to seq 9 (CC-A finding, 2026-12-05): seq"
    " 9 anchored the null digest, accepted as a route probe "
    "before fail-closed input validation stood. Seq 9 stands as "
    "filed - the chain is appen"
)


def entry_hash(prev, payload):
    line = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256((prev + "\n" + line).encode("utf-8")).hexdigest()


class _Writer:
    """An append-only chain of {seq, prev, payload, hash} entries."""

    def __init__(self):
        self.entries = []

    def _label(self, label):
        raise NotImplementedError

    def write(self, digest, label):
        prev = self.entries[-1]["hash"] if self.entries else GENESIS
        payload = {"digest": digest, "label": self._label(label)}
        entry = {"seq": len(self.entries) + 1, "prev": prev, "payload": payload,
                 "hash": entry_hash(prev, payload)}
        self.entries.append(entry)
        return entry


class TruncatingWriter(_Writer):
    """The failure: the label is cut at LIMIT and nothing says so."""

    def _label(self, label):
        return label[:LIMIT]


class FullWriter(_Writer):
    """The twin's writer, and the anchor writer after the cure."""

    def _label(self, label):
        return label


def replay(entries):
    """MATCH when every hash follows from the entry before it.

    Replay reads what was written. It has no access to what was meant,
    so a chain of cut labels replays to MATCH.
    """
    prev = GENESIS
    for entry in entries:
        if entry["prev"] != prev or entry["hash"] != entry_hash(prev, entry["payload"]):
            return "DIVERGED"
        prev = entry["hash"]
    return "MATCH"


def detect_cut(written, twin):
    """Compare a written label with its twin's label.

    Returns a dict with a verdict: CUT (with the position and the lost
    text), INTACT, DIFFERENT_TEXT (the twin is not a longer copy of the
    written label, so it cannot say what was lost), or NO_TWIN.
    """
    if twin is None:
        return {"verdict": "NO_TWIN", "written_length": len(written)}
    if written == twin:
        return {"verdict": "INTACT", "written_length": len(written)}
    if twin.startswith(written):
        return {"verdict": "CUT", "position": len(written), "lost": twin[len(written):],
                "written_length": len(written), "twin_length": len(twin)}
    return {"verdict": "DIFFERENT_TEXT", "written_length": len(written), "twin_length": len(twin)}


def twin_label(entry, twin_entries):
    """The label of the twin entry: the one carrying the same digest."""
    for other in twin_entries:
        if other["payload"]["digest"] == entry["payload"]["digest"]:
            return other["payload"]["label"]
    return None


def indications(labels):
    """What the record alone offers, graded INDICATION and nothing more.

    A label is flagged when it sits at the longest length on the chain
    and that length is shared, or when it ends inside a word. Neither
    is a detection: a label may honestly be that long, and a cut that
    lands at the end of a sentence leaves neither sign.
    """
    longest = max((len(label) for label in labels), default=0)
    shared = sum(1 for label in labels if len(label) == longest) > 1
    out = []
    for label in labels:
        signs = []
        if shared and len(label) == longest:
            signs.append("AT_SHARED_LONGEST_LENGTH")
        if label and label[-1].isalnum():
            signs.append("ENDS_INSIDE_A_WORD")
        out.append({"grade": "INDICATION" if signs else "NONE", "signs": signs})
    return out


def mapping(written_entries, twin_entries):
    """The remediation for what was already filed.

    Leaves every written entry as it stands. Gives the full text for
    each cut label a twin can restore, and names the entries it cannot
    speak for: those sitting at the limit with no twin. Naming them is
    not a finding that they were cut; it is the list a reader is owed.
    """
    recovered, unresolved = {}, []
    for entry in written_entries:
        twin = twin_label(entry, twin_entries)
        found = detect_cut(entry["payload"]["label"], twin)
        if found["verdict"] == "CUT":
            recovered[entry["seq"]] = twin
        elif found["verdict"] == "NO_TWIN" and found["written_length"] == LIMIT:
            unresolved.append(entry["seq"])
    return {"recovered": recovered, "at_limit_without_twin": unresolved}
