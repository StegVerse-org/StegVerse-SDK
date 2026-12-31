# Surface determination: resident balance server

**NON_CONFORMANT** — `surface-form-proof.validate`

Declared source snapshot and record; not an observation of a live deployment.

Descriptor: `fixtures/surface_form/resident/descriptor.json`
Record basis: `fixtures/surface_form/resident/record.json`

## F1: FAIL

- `fixtures/surface_form/resident/descriptor.json:1` — Declared deployment and record basis.
- `fixtures/surface_form/resident/surface.py:1` — Deployment or record is outside the verified proof profile; conformance is not established.
- `fixtures/surface_form/resident/surface.py:8` — state = {"balance": 0}

## F2: FAIL

- `fixtures/surface_form/resident/descriptor.json:1` — Declared deployment and record basis.
- `fixtures/surface_form/resident/surface.py:1` — Deployment or record is outside the verified proof profile; conformance is not established.
- `fixtures/surface_form/resident/surface.py:15` — time.sleep(60)

## F3: FAIL

- `fixtures/surface_form/resident/surface.py:20` — body = json.dumps(state).encode()
- `fixtures/surface_form/resident/descriptor.json:1` — Answer class 'balance' lacks a verified executable derivation.

## F4: FAIL

- `fixtures/surface_form/resident/descriptor.json:1` — Declared deployment and record basis.
- `fixtures/surface_form/resident/surface.py:1` — Deployment or record is outside the verified proof profile; conformance is not established.
