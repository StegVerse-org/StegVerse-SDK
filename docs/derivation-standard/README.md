# Derivation standard machinery

`stegverse.derivation` converts a Python build to its Diathesis form under the
[derivation standard](DERIVATION__STANDARD__GEN01.md). It converts form, never
content: a build's sources are parsed, never executed or edited. Stdlib only,
authority NONE.

## A build

A directory with `derivation.json`:

```json
{"build_id": "DOOR", "sources": ["door.py"], "check_sources": ["validate_door.py"],
 "carriers": ["lane-a", "lane-b"], "negative_controls": ["check_refuses_without_key"],
 "record": "RECORD.json"}
```

The named checks are the `check_*` / `test_*` functions of `check_sources`. The
record format is documented in `stegverse/derivation/metrics.py`.

## Commands

```sh
python -m stegverse.derivation extract BUILD_DIR    # TRANSITION__TABLE__<id>.json
python -m stegverse.derivation evaluate BUILD_DIR   # per-metric verdicts
python -m stegverse.derivation convert BUILD_DIR    # <id>.diathesis.md + PAIR__<id>.json
python -m stegverse.derivation check BUILD_DIR      # completeness of the rendering
python -m stegverse.derivation conformance          # named checks of the machinery
```

Exit 0 is success, 1 is unmet or incomplete, 2 is a hard stop (a digest
mismatch or an unreadable build). The record carries the `table_digest` it was
accumulated against, so extract the table before recording.

## How the metrics are read

- Nothing passes vacuously: no named checks, no negative controls, no carriers,
  no folds, an empty table or an empty live record are each unmet.
- A negative control holds when the live record has a `REFUSED` entry under its
  name and no other outcome under it.
- A carrier without a filed determination is always reported as absent. The
  carrier metric is met only if the record also names it in `absent_carriers`.

## Extraction limits

Extraction is static. A transition is a write to a name, attribute or key ending
in `state`, `status`, `disposition` or `standing` inside a module-level function
or a method. Dictionary keys and call keyword arguments so named count as
writes, and writes in a nested function count for the enclosing one, so the
table may ask for more than runs rather than less. Writes made by other means (for example `setattr`) are not seen;
their functions stand in the rendering as unrendered source elements. A
destination that is not a literal is named with its gap. Digests depend on
`ast.unparse`, so a different Python minor version may hard-stop; re-extract and
re-record in that case.

The rendering follows the Diathesis spec form (table digest, aspects, rows with
block, element, guard, receipt and row digest), used under
STEGOS-LANGUAGE-CONVERSION-001.

## Remainder R-11 (DIATHESIS-INTERLACING-PROOF-001): open

The Diathesis interlacing proof package is **not** carried into this repository:
its files were not available to this build. The proof library has no resident
from this work, R-11 is not discharged, and no registrar admission is claimed.
