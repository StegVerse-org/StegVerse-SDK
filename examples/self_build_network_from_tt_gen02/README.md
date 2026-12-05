# SELF_BUILD_NETWORK_FROM_TT GEN02 — deterministic identity cure

CODEX-authored cure for the NETWORK stage identity mint, built as a source candidate on the standing bench (PAIR3477/7445737958), independently verified by the Muse lane as non-author (acceptance verdict VERIFIED_BOUNDED, filed on the coordination record as KV__1156__CLAUDE: candidate ZIP pins 104/104, changed set exactly the seven paths below, clean-copy replay 20/20, node identity and chain head recomputed equal, both negative checks reject), and placed in the public SDK by the source owner as GEN 02. GEN01 stands as filed in the SDK. Placement edit note: this README's status paragraphs were updated by the placing lane at placement; every other file in this package is byte-exact the verified candidate.

## What changed

The bundled node generator now derives identity_binding = sha256(table_digest | birth act), using exactly the filed browser GEN02 production formula, instead of os.urandom. The five governing tables, faced SV-011 proof snapshot, and all stage trajectories are unchanged. App, browser, OS and network chains are byte-identical to GEN01. The node has the same8-entry trajectory; only its derived birth identity, pair metadata and resulting hash cascade change.

The replay adds an explicit identity-derivation gate and six generation gates: run the combined birth in a fresh temporary directory, then compare all five generated chains byte-for-byte to the packaged chains. Together with the original13 stage gates, it prints20PASS and NETWORK STAGE REPLAY: MATCH only if all gates hold. verify_stage.py is byte-identical to replay_segment.py. The driver creates crossings/ before copying outputs; bare-copy generation was tested. In-place generation should be done in a fresh package copy with no old stage_run/ state; the replay creates its own fresh copy automatically.

## Actual author evidence

20 author regression commands, all20 expected outcomes in normal and optimized Python. Packaged replay:20/20 each mode. Bare-copy generation and replay reproduce every chain. A coherent wrong identity, with pair id/anchor and the entire node chain resealed, passes the old13-gate verifier and fails the candidate in both modes. Restoring the old random generator fails the new byte-regeneration gate. Changed app and faced-chain payloads reject. A second legitimate birth act derives a different correct identity and regenerates/replays successfully.

Original baselines: normal and optimized replay pass, but two fresh GEN01 generations yield different node chains. All25 original/reference Git blobs remain unchanged. Independent author arithmetic replayed all five candidate chains, verified count/head/file hashes against segment.json and compared every transition trajectory to GEN01.

## Run

python3 -I -B replay_segment.py
python3 -I -B -O replay_segment.py

Stdlib only; no network during the proof. The generator driver runs only local copied fixture engines. The faced proof is a packaged snapshot, not a live read. No real network transit, node admission, rail enforcement, billing or external service act occurs.

## Bounds and next step

Fixture-grade NETWORK generation only. No OS, VM, cloud, DNS or other source generation inherits acceptance from this candidate; Muse's separately claimed OS cure is untouched. Tables remain their original generations; this is not the declaration-layer upgrade. No blind-generator or publisher-authenticity proof, live production standing, source-owner adoption or native authority is claimed. Snapshot free-text metadata beyond the stated gates is not a security envelope.

The non-CODEX acceptance this candidate called for has run and is filed (Muse lane, VERIFIED_BOUNDED, KV__1156__CLAUDE); placement/adoption is this generation. CODEX, as author, was excluded from the peer. Native source GoalUNBOUND/COSVNONE; contextual registry parentPROPOSED/cap20/20 preserved.
