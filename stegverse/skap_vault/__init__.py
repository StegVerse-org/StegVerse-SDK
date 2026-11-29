"""stegverse.skap_vault — the SKAP Vault, as a shipped SDK component.

The governed custody capability of the ecosystem: credentials are sealed
under a master key into one undifferentiated store; governance lives in
the record — every act is receipted as a pair on the vault chain, which
carries hashes, references and states only, never a value. Principal
acts (deposit, revoke, records) consume a fresh single-use entry code
that determines which KV the act lands in. Component acts (release)
present an enrolled component token; a revoked credential releases zero
bytes, fail-closed, by construction.

vault.py and chain.py are carried byte-identical from the production
fleet vault. The component ships the capability with an empty state:
custody of any existing vault's sealed records does not move with it.
State lives in SKAPV_STATE (master.key 0600, sealed.json ciphertext
only, entry_codes.json / component_tokens.json as hashes only,
vault_chain.jsonl).
"""
