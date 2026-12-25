"""Failure specimen F-31: the act under no named rule.

Before anchor chain entry 292 (2026-12-18), anchor entries were
written with no governing_rule, no back_reference, and no
reopening_condition in their payloads: the writer's rule was
implicit, and an act that names no rule cannot be graded
against one. Entry 292 adopted CURE-2 - it anchors the dated
rule artifact ANCHOR__WRITER__RULE__01 and is the first entry
under the named rule; under CURE-2 the writer loads the
artifact from its own record and verifies its SHA-256 against
its pin before naming it.

This module carries the three acts of the lesson:

- RULE_ARTIFACT_TEXT / RULE_PIN: a dated rule artifact and the
  pin its writer verifies it against. The pin is the artifact
  text's real SHA-256 (the test suite recomputes it).
- RuledWriter: the remediation as it stands - loads the
  artifact, verifies the hash against the pin, and only then
  writes entries naming the rule, with back_reference and
  reopening_condition carried in every payload. A tampered
  artifact (or a wrong pin) is refused, and the refusal is
  receipted.
- reader_check(entries): the detection, run reader-side - it
  flags every entry whose payload lacks any of the three
  fields. pre_rule_entry() builds the historical form so the
  suite can show the check drawing the line.
"""
import hashlib

RULE_NAME = "SPECIMEN__WRITER__RULE__01"

RULE_ARTIFACT_TEXT = (
    "SPECIMEN__WRITER__RULE__01 (dated 2026-12-24)\n"
    "1. An entry names the rule it stands under in its "
    "governing_rule field.\n"
    "2. An entry carries its back_reference, or states its "
    "absence in the field as ABSENT_NO_REFERENT.\n"
    "3. An entry states its reopening_condition.\n"
    "4. The writer loads this artifact from its own record and "
    "verifies its SHA-256 against the pin before naming it; "
    "an artifact that fails the pin is not named.\n")

# The pin: the SHA-256 of RULE_ARTIFACT_TEXT as filed. The
# test suite recomputes it from the text; a pin that does not
# match the text is itself the failure this specimen refuses.
RULE_PIN = "73de49166a02c0fadf19e5ec4a8619c0b1ffb06a29eeda636fee476eaa0336ff"

REQUIRED_FIELDS = ("governing_rule", "back_reference",
                   "reopening_condition")


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pre_rule_entry(digest, label):
    """An entry in the historical (pre-292) form: digest,
    label, payment - and nothing else."""
    return {"digest": digest, "label": label,
            "payment": {"ref": None, "standing": "NONE"}}


def reader_check(entries):
    """The detection, run reader-side over a set of entries:
    returns [(entry, missing_fields)] for every entry whose
    payload lacks any of the three fields CURE-2 requires.
    Needs no writer's cooperation; absence is the finding."""
    flagged = []
    for e in entries:
        missing = [f for f in REQUIRED_FIELDS if f not in e]
        if missing:
            flagged.append((e, missing))
    return flagged


class RuledWriter:
    """The writer as remediated: it names the rule only after
    verifying the artifact against its pin."""

    def __init__(self, artifact_text, pin):
        self.artifact_text = artifact_text
        self.pin = pin
        self.entries = []
        self.refusals = []

    def rule_verified(self):
        return sha256_hex(self.artifact_text) == self.pin

    def write_entry(self, digest, label,
                    back_reference="ABSENT_NO_REFERENT",
                    reopening_condition="NOT_INDETERMINATE"):
        if not self.rule_verified():
            receipt = {
                "refused": True,
                "failed_predicate": "RULE_ARTIFACT_PIN_MISMATCH",
                "artifact_sha256": sha256_hex(self.artifact_text),
                "pin": self.pin,
                "label": label,
            }
            self.refusals.append(receipt)
            return receipt
        entry = {
            "digest": digest,
            "label": label,
            "governing_rule": RULE_NAME,
            "back_reference": back_reference,
            "reopening_condition": reopening_condition,
            "payment": {"ref": None, "standing": "NONE"},
        }
        self.entries.append(entry)
        return {"issued": True, "entry": entry}
