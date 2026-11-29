# stegverse.skap_vault — the SKAP Vault component

The ecosystem's governed custody capability, shipped as an SDK component
in standing form. `vault.py` + `chain.py` are the production fleet vault,
byte-identical; the component installs with an **empty state** — it is
the capability, not any existing vault's custody.

**How it works.** A credential value is sealed (HMAC-stream cipher +
integrity tag) under the vault's master key and stored as ciphertext
only. Its reference is `SKAP://{kv_id}/{label}`, bound at deposit to a
destination stated as `@<entity>`. Every act writes a receipt pair to
`vault_chain.jsonl`, which carries hashes, references and states only —
never a value — and replays to a verdict like every ecosystem ledger.

**Governance.** Deposit, revoke and records each consume a fresh
single-use entry code (900 s) issued for one KV: an act lands only in
the KV its code belongs to, and a spent, expired or unknown code is
refused in the six-field grammar. Release is a component act: an
enrolled component presents its token and receives the value in the
response body only. Release after revocation is **fail-closed** — the
refusal is receipted and zero bytes leave.

## Use

```
stegverse-skap-vault serve  --state <dir> [--port 8812]
stegverse-skap-vault issue  <kv_id> --state <dir>
stegverse-skap-vault enroll <component-name> --state <dir>
# acts: POST /deposit /release /revoke /records, GET /replay, /health
```

## Bounds

The chain proves the vault's acts; it does not hold the values, and the
sealed store is only as safe as its master key (0600, in the state dir).
Shipping the component confers no custody and no access to any standing
vault's records.
