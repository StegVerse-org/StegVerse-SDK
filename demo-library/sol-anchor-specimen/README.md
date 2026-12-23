# Solana Anchor head specimen

This is **research grade**, not a standing anchor. A successful dispatcher run
gives it only **local-validator executed grade**. Devnet deployment is
outstanding as the separate SOL-ANCHOR-SPECIMEN stage 2; no devnet or mainnet
deployment is performed here.

The program has one `head` PDA. The first initializer chooses the genesis
sequence and 32-byte head and becomes its authority; this is not a trusted
genesis or a production authority-selection scheme. Only that signer can
advance it, and the program requires both the exact next u64 sequence and the
stored predecessor. Sequence overflow is refused. It does not validate the
meaning or provenance of a head.

The existing validation dispatcher selects `sol-anchor-specimen.validate` for
changes to this directory or the task catalog. Its pinned step installs Rust
1.94.0, Anchor 1.1.2 via AVM, and Solana CLI 3.1.10. It makes two clean builds
with the same generated program ID and locked dependencies, compares and prints
their SHA-256 hashes, starts a local validator, deploys to it, and runs the
tests. It creates disposable program and payer keypairs in a temporary
directory, funds the payer only from the local faucet, and deletes the directory
on exit. No deployer key is checked in or supplied as a secret.

For evidence, open the relevant commit's **Stable validator dispatcher** Actions
run and its `sol-anchor-specimen.validate` job. The log shows the two matching
hashes, the local deployment's program ID and `solana program show`, the test
results, and the catalog verdict. A successful run is a receipt for that
ephemeral local cluster, not a persistent public witness. Link that run on
issue #623 once it succeeds; the ID is regenerated for each run.

To run the same route locally from the repository root, use
`python3 tools/tasks/run_catalog.py run --group sol-anchor-specimen.validate`.
It installs the pinned tools and requires network access to their releases and
package registries. It binds the test validator to localhost on port 8899.
