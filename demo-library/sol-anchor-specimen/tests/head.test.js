const assert = require("node:assert/strict");
const { test } = require("node:test");
const crypto = require("node:crypto");
const anchor = require("@anchor-lang/core");
const { Keypair, PublicKey, SystemProgram, LAMPORTS_PER_SOL } = require("@solana/web3.js");
const idl = require("../target/idl/sol_anchor_specimen.json");

// v4 (cure round 3). Production commitments, bound in the
// deployment assertions only: the SLH-DSA successor
// PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02 (only its SHA-256) and
// the sha256 of the sealed migration secret
// SPECIMENS-MIGRATION-SECRET-V3-01.
const SUCCESSOR_COMMITMENT = [49, 174, 252, 211, 62, 11, 135, 74, 51, 78, 38, 46, 149, 234, 20, 194, 191, 44, 52, 99, 90, 237, 195, 165, 245, 181, 233, 180, 180, 115, 169, 171];
const MIGRATION_KEY_HASH = [22, 27, 9, 66, 233, 245, 215, 73, 224, 121, 164, 172, 235, 112, 105, 10, 152, 216, 220, 204, 131, 209, 149, 241, 66, 188, 171, 10, 124, 130, 252, 204];
// The designated initializer: derived from the fixed test
// seed [7;32], matching DESIGNATED_INITIALIZER in the program.
const DESIGNATED = Keypair.fromSeed(new Uint8Array(32).fill(7));
// Test-local flow material (stand-in pubkey/signature bytes of
// the right shape; the program enforces the hash bindings).
const TEST_SECRET = Array.from(Buffer.from("stegverse v4 test migration key".padEnd(32, "\0")));
const sha256 = (buf) => Array.from(crypto.createHash("sha256").update(buf).digest());
const TEST_KEY_HASH = sha256(Buffer.from(TEST_SECRET));
const PUB32 = Array.from({ length: 32 }, (_, i) => i + 1);
const SUCC_COMMIT = sha256(Buffer.from(PUB32));
const SIG_BYTES = Array.from(Buffer.from("v4-test-slh-dsa-signature-bytes"));
const SIG_HASH = sha256(Buffer.from(SIG_BYTES));
const NEXT_SUCCESSOR = sha256(Buffer.from("V4-REHEARSAL-NEXT-SUCCESSOR"));
const NEXT_KEY_HASH = sha256(Buffer.from("V4-REHEARSAL-NEXT-MIGRATION-SECRET"));

function migrationCommit(secret, newAuthority, nextSucc, nextKeyHash, sigHash, headAccount, rotations) {
  const rot = Buffer.alloc(8);
  rot.writeBigUInt64LE(BigInt(rotations));
  return sha256(Buffer.concat([
    Buffer.from(secret), newAuthority.toBuffer(), Buffer.from(nextSucc),
    Buffer.from(nextKeyHash), Buffer.from(sigHash), headAccount.toBuffer(), rot,
  ]));
}

test("local validator enforces the v4 head discipline", async (t) => {
  const provider = anchor.AnchorProvider.env();
  assert.equal(new URL(provider.connection.rpcEndpoint).hostname, "127.0.0.1");
  const program = new anchor.Program(idl, provider);
  const payer = provider.wallet.publicKey;
  const [headAccount] = PublicKey.findProgramAddressSync([Buffer.from("head")], program.programId);
  const genesis = Array(32).fill(1);

  async function state() {
    const value = await program.account.chainHead.fetch(headAccount);
    return {
      seq: value.seq.toString(),
      head: Array.from(value.head),
      authority: value.authority.toBase58(),
      successorCommitment: Array.from(value.successorCommitment),
      migrationKeyHash: Array.from(value.migrationKeyHash),
      rotations: value.rotations.toString(),
      migratedBySuccessor: value.migratedBySuccessor,
      pendingCommit: Array.from(value.pendingCommit),
    };
  }

  async function refused(method, code, signers = []) {
    const transaction = await method.transaction();
    const blockhash = await provider.connection.getLatestBlockhash("confirmed");
    transaction.recentBlockhash = blockhash.blockhash;
    transaction.feePayer = payer;
    if (signers.length) transaction.partialSign(...signers);
    const signed = await provider.wallet.signTransaction(transaction);
    const signature = await provider.connection.sendRawTransaction(signed.serialize(), {
      skipPreflight: true,
    });
    const result = await provider.connection.confirmTransaction({ signature, ...blockhash }, "confirmed");
    assert.deepEqual(result.value.err, { InstructionError: [0, { Custom: code }] });
  }

  async function waitSlots(n) {
    const start = await provider.connection.getSlot();
    while ((await provider.connection.getSlot()) < start + n) {
      await new Promise((r) => setTimeout(r, 200));
    }
  }

  await t.test("fund the designated initializer", async () => {
    const tx = new anchor.web3.Transaction().add(
      SystemProgram.transfer({
        fromPubkey: payer,
        toPubkey: DESIGNATED.publicKey,
        lamports: LAMPORTS_PER_SOL,
      })
    );
    await provider.sendAndConfirm(tx, []);
  });

  await t.test("a non-designated initializer is refused (R3-14)", async () => {
    const stranger = Keypair.generate();
    // Fund the stranger: Anchor's init creates the account with the
    // caller as payer BEFORE the handler's designated check runs, so
    // an unfunded caller fails in the system program (Custom 1) and
    // the program's own refusal (6011) is never reached.
    const fund = new anchor.web3.Transaction().add(
      SystemProgram.transfer({
        fromPubkey: payer,
        toPubkey: stranger.publicKey,
        lamports: LAMPORTS_PER_SOL / 10,
      })
    );
    await provider.sendAndConfirm(fund);
    await refused(
      program.methods.initialize(new anchor.BN(0), genesis, SUCC_COMMIT, TEST_KEY_HASH, new anchor.BN(10), new anchor.BN(80)).accountsStrict({
        headAccount, authority: stranger.publicKey, systemProgram: SystemProgram.programId,
      }),
      6011, [stranger]
    );
  });

  await t.test("initialize by the designated key stores the flow state", async () => {
    await program.methods.initialize(new anchor.BN(0), genesis, SUCC_COMMIT, TEST_KEY_HASH, new anchor.BN(10), new anchor.BN(80)).accountsStrict({
      headAccount, authority: DESIGNATED.publicKey, systemProgram: SystemProgram.programId,
    }).signers([DESIGNATED]).rpc();
    const s = await state();
    assert.equal(s.authority, DESIGNATED.publicKey.toBase58());
    assert.deepEqual(s.successorCommitment, SUCC_COMMIT);
    assert.deepEqual(s.migrationKeyHash, TEST_KEY_HASH);
  });

  await t.test("advance derives the head from the record bytes", async () => {
    const rec = Buffer.from("a record to anchor");
    await program.methods.advance(rec).accountsStrict({
      headAccount, authority: DESIGNATED.publicKey,
    }).signers([DESIGNATED]).rpc();
    const s = await state();
    assert.equal(s.seq, "1");
    assert.deepEqual(s.head, sha256(rec));
  });

  await t.test("another signer cannot advance the head", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    await refused(program.methods.advance(Buffer.from("x")).accountsStrict({
      headAccount, authority: stranger.publicKey,
    }), 2001, [stranger]);
    assert.deepEqual(await state(), before);
  });

  const migrated = Keypair.generate();
  async function stage() {
    const s = await state();
    const commit = migrationCommit(TEST_SECRET, migrated.publicKey, NEXT_SUCCESSOR, NEXT_KEY_HASH, SIG_HASH, headAccount, s.rotations);
    const stranger = Keypair.generate();
    await program.methods.commitMigration(commit, SIG_HASH, migrated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    return stranger;
  }

  await t.test("a staged commit cannot be overwritten", async () => {
    await stage();
    const before = await state();
    const stranger = Keypair.generate();
    await refused(program.methods.commitMigration(Array(32).fill(9), SIG_HASH, migrated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6006, [stranger]);
    assert.deepEqual((await state()).pendingCommit, before.pendingCommit);
  });

  await t.test("a too-young reveal is refused", async () => {
    const stranger = Keypair.generate();
    await refused(program.methods.migrateBySuccessor(TEST_SECRET, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, Buffer.from(SIG_BYTES)).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6005, [stranger]);
  });

  await t.test("front-run: an observer's reveal can only complete the staged migration, to the staged authority", async () => {
    await waitSlots(12);
    // The new authority is bound in the staged state, not
    // supplied by the caller, so there is nothing to redirect:
    // the attacker's own reveal executes the staged migration
    // to the staged authority, never to the attacker.
    const attacker = Keypair.generate();
    await program.methods.migrateBySuccessor(TEST_SECRET, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, Buffer.from(SIG_BYTES)).accountsStrict({
      headAccount, caller: attacker.publicKey,
    }).signers([attacker]).rpc();
    const s = await state();
    assert.equal(s.authority, migrated.publicKey.toBase58());
    assert.notEqual(s.authority, attacker.publicKey.toBase58());
    assert.equal(s.migratedBySuccessor, true);
    assert.deepEqual(s.successorCommitment, NEXT_SUCCESSOR);
    assert.deepEqual(s.migrationKeyHash, NEXT_KEY_HASH);
  });

  await t.test("an expired commit can be cleared and restaged", async () => {
    await stage();
    const stranger = Keypair.generate();
    await refused(program.methods.clearExpiredCommit().accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6007, [stranger]);
    await waitSlots(85);
    await program.methods.clearExpiredCommit().accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    assert.deepEqual((await state()).pendingCommit, Array(32).fill(0));
  });
});
