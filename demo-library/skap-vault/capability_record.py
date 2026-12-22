"""Catalog record for stegverse:capability:skap-vault:v1.

Drop into the RECORDS dict in stegverse/kv_assistant/capabilities.py,
in the same form as the chamber / messaging / projection / tending
records. The apparatus path names the specimen vault implementation
as carried into the Demo Library tree; when the capability is built
into the package proper, the path names the package's own module.
"""

RECORD = {
    "stegverse:capability:skap-vault:v1": {
        "name": "skap-vault",
        "title": "The SKAP Vault",
        "description": (
            "The SKAP Vault is the KV's custody surface: a secret is "
            "deposited sealed, the vault holds ciphertext and a digest "
            "only, and material is unsealed per call and never cached. "
            "Release is governed: the vault desk issues a signed, "
            "short-lived warrant bound to one deposited ref, one act "
            "kind, and a requester the ref's binding names, and the "
            "vault releases only against that warrant. Deposits, "
            "warrant issuances, releases, and refusals are all "
            "receipted acts on the vault's own hash-linked chain, "
            "which replays to MATCH at query time."),
        "apparatus": {
            "apparatus/specimen_skap_vault.py": "specimen_skap_vault.py",
        },
        "bounds": (
            "Specimen form: keys are generated per vault at runtime "
            "and never persisted; this record teaches and proves the "
            "shape. Production custody stands in the ecosystem SKAP "
            "Vault under its own bindings and is never carried in a "
            "repository."),
    },
}
