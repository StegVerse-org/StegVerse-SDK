# Failure specimen F-33 — the field the builder dropped

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-33,
*The Field the Builder Dropped*
(steglearn.stegverse.org/failure-dropped-field).

The specimen of record is anchor chain entry 324 (2026-12-24):
a unified segment close issued without its segment manifest
field at all — the payload builder dropped `manifest_sha256`,
so the close stood with nothing for a reader to check the
segment against. Every field present was well-formed; a form
check over the fields that arrived condemns nothing, because
the field it most needs to examine never arrived. The
following entry, AC 325 ("PQ MANIFEST BINDING (correction of
the AC 324 twin close)"), supplied the binding — the ethereum
rail v2 successor manifest, whose hash the DCAC twin carried.
The close itself was never edited.

This directory carries the experiment:

- `close_builder.py` — the required-fields schema, the
  completeness check (the detection), the form check (kept
  to show its limit), the buggy builder (the failure,
  reproduced), the guarded builder (the remediation, with
  refusals receipted), and the binding entry (the AC 325
  form).
- `test_close_builder.py` — the proof suite: the buggy
  builder's close passes a form-only check and fails
  completeness; completeness names each missing field; the
  verdict condemns the defective close at the completeness
  stage, before form; the guarded builder refuses the
  incomplete close and receipts the refusal, and issues the
  complete close; the binding entry supplies the missing
  binding and leaves the close dict unchanged.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen is
the builder/reader pair and its predicates, in miniature.
