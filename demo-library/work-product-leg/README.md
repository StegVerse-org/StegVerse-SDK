# Work-Product Leg — SDK Demo Library item

The runnable form of the work-product anchor leg: DOOR__CONVERSION__10,
as amended (01 one-act presentation; 02 the connections; 03 key release;
04 owner and replayer; 05 worldwide replayability, nothing required).
Registered build: WORK-PRODUCT-ANCHOR-LEG-001 (StegVerse-Labs/.github,
pairings on issue #3657).

## The shape

The owner's whole part is one act: **submit the media file.** The
automation derives the intro snippet, encrypts the full segment
(AES-256-GCM), builds the canonical manifest (work, owner NodeID and
attribution, both segments by hash, the rights section), computes the
anchor payload the door would stage, and holds the key in custody.

The replayer's whole part is the owner's named acts. On their receipted
accomplishment the key releases; the full segment then replays, and
**every replay is receipted with its per-replay compensation to the
owner**. Nothing is bought and ownership never moves: the replayer
retains a capability to replay, under the owner's requirements. No
contracts, no counsel, no platform permission — the requirements are
anchored, the acts are receipted, the compensation settles against
receipts.

## Run it

```bash
node run_demo.js
```

Generates a scratch 45-second media file and rehearses the whole flow
with assertions: submission; the free snippet (15s); replay refused
without a released key (`KEY_NOT_RELEASED`); release refused before the
acts (`ACTS_NOT_ACCOMPLISHED`); the named act accomplished and
receipted; the key released; two replays, byte-identical, the
capability retained between them; a tampered sealed segment refused
(`FULL_SEGMENT_INTEGRITY`); and a final verification in which the
manifest, both segment hashes, and all three ledgers (acts, releases,
replays) recompute, with the owner's compensation total standing at
2 replays × 0.25 Steg. The run that produced `demo-output.json`
passed 11/11 checks.

## Demo boundaries (stated, not hidden)

This is a proof of shape. The acts ledger stands in for the published
chains; the custody file stands in for SKAP sealed custody; key
delivery writes to a local outbox standing in for StegMessage; the
anchor payload is computed against the published Anchor Chain head
(AC 370) but not issued — issuance runs through the standing
establishment loop (DOOR__CONVERSION__06), and the production legs
(the door route on the anchor-door Worker, NodeID verification,
StegMessage tracking, settlement on the live rails) are the
registered build's remaining work.
