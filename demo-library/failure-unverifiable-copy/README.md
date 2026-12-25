# Failure specimen F-36 — the copy that cannot carry the check

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-36,
*The Copy That Cannot Carry the Check*
(steglearn.stegverse.org/failure-unverifiable-copy).

The specimen of record is assessment round 3, finding R3-09
(2026-12-24): the published recheck folder carried the two
anchor chain exports, so the chains recomputed offline, but
the rail exports the verifier also consumes existed only on
the live rail faces — the published copy could not support
the full offline verification it invited. The item stands
noted-not-cured from round 3. This specimen demonstrates the
detection (the inventory, run disconnected) and the
complete-bundle form the standing remediation takes —
publish the exports the check consumes, byte-exact, with the
copy. It does not claim the recheck folder itself is cured.

This directory carries the experiment:

- `bundle.py` — a verifier over toy chain files (a simple
  hash fold). `verify_bundle(bundle_dir, required_inputs)`
  reads only inside the bundle directory: if any required
  input is absent it returns a refusal naming exactly the
  missing inputs and no verdict; if all six named inputs
  (two chain exports, four rail exports) are present it
  replays each and returns MATCH or MISMATCH.
- `test_bundle.py` — the proof suite: the chain-only bundle
  is refused, naming exactly the four rail exports, with no
  verdict issued; an empty bundle names all six; one missing
  input is named alone; the verifier refuses even when the
  missing files sit in the working directory (no fallback);
  a complete bundle reaches MATCH from its own files; and
  tampering with one bundled rail or chain export changes
  the verdict to MISMATCH, naming the altered input.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the inventory boundary between a check and its copy, in
miniature.
