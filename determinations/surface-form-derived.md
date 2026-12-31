# Surface determination: access-derived balance page

**CONFORMANT** — `surface-form-proof.validate`

Declared source snapshot and record; not an observation of a live deployment.

Descriptor: `fixtures/surface_form/derived/descriptor.json`
Record basis: `fixtures/surface_form/derived/record.json`

## F1: PASS

- `fixtures/surface_form/derived/surface.py:11` — Each access reads the published record and folds its events.
- `fixtures/surface_form/derived/record.json:1` — Record export used by the surface.

## F2: PASS

- `fixtures/surface_form/derived/surface.py:7` — Pinned complete surface runs at access; it has no timer or watcher.

## F3: PASS

- `fixtures/surface_form/derived/surface.py:20` — Executed the surface's WSGI access path.
- `fixtures/surface_form/derived/derive.py:7` — Executed the independent record derivation.
- `balance`: MATCH; served `{"balance": 6}`, recomputed `{"balance": 6}`.

## F4: PASS

- `fixtures/surface_form/derived/surface.py:8` — POST input is accepted without an input gate.
