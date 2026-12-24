const assert = require("node:assert/strict");
const { test } = require("node:test");
const crypto = require("node:crypto");
const anchor = require("@anchor-lang/core");
const { Keypair, PublicKey, SystemProgram } = require("@solana/web3.js");
const idl = require("../target/idl/sol_anchor_specimen.json");

// The specimens' v3 post-quantum successor (SLH-DSA-SHA2-128s,
// SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02): only the
// SHA-256 commitment is bound here. The v2 successor's public
// key is published; under rule 02 it proves nothing.
const SUCCESSOR_COMMITMENT = [49, 174, 252, 211, 62, 11, 135, 74, 51, 78, 38, 46, 149, 234, 20, 194, 191, 44, 52, 99, 90, 237, 195, 165, 245, 181, 233, 180, 180, 115, 169, 171];
const MIGRATION_KEY_HASH = [22, 27, 9, 66, 233, 245, 215, 73, 224, 121, 164, 172, 235, 112, 105, 10, 152, 216, 220, 204, 131, 209, 149, 241, 66, 188, 171, 10, 124, 130, 252, 204];
// The v2 successor's published public key — the round-2 attack
// presents exactly this value.
const PUBLISHED_PUBKEY = [136, 140, 44, 43, 157, 193, 133, 114, 153, 164, 149, 129, 131, 56, 88, 7, 144, 31, 27, 166, 196, 136, 44, 211, 48, 104, 164, 197, 133, 181, 151, 122];
// Test-local migration secrets for the flow tests.
const TEST_SECRET = Array.from(Buffer.from("stegverse v3 test migration key".padEnd(32, "\0")));
const TEST_NEXT_SECRET = Array.from(Buffer.from("stegverse v3 test next key v2".padEnd(32, "\0")));
const sha256 = (buf) => Array.from(crypto.createHash("sha256").update(buf).digest());
const TEST_KEY_HASH = sha256(Buffer.from(TEST_SECRET));
const NEXT_KEY_HASH = sha256(Buffer.from(TEST_NEXT_SECRET));
const NEXT_SUCCESSOR = Array(32).fill(7);

function migrationCommit(secret, newAuthority, nextSucc, nextKeyHash, headAccount, rotations) {
  const rot = Buffer.alloc(8);
  rot.writeBigUInt64LE(BigInt(rotations));
  return sha256(Buffer.concat([
    Buffer.from(secret), newAuthority.toBuffer(), Buffer.from(nextSucc),
    Buffer.from(nextKeyHash), headAccount.toBuffer(), rot,
  ]));
}

test("local validator enforces the head discipline", async (t) => {
  const provider = anchor.AnchorProvider.env();
  assert.equal(new URL(provider.connection.rpcEndpoint).hostname, "127.0.0.1");
  const program = new anchor.Program(idl, provider);
  const authority = provider.wallet.publicKey;
  const [headAccount] = PublicKey.findProgramAddressSync([Buffer.from("head")], program.programId);
  const genesis = Array(32).fill(1);
  const next = Array(32).fill(2);
  const other = Array(32).fill(3);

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
    };
  }

  async function refused(method, code, signers = []) {
    const transaction = await method.transaction();
    const blockhash = await provider.connection.getLatestBlockhash("confirmed");
    transaction.recentBlockhash = blockhash.blockhash;
    transaction.feePayer = authority;
    if (signers.length) transaction.partialSign(...signers);
    const signed = await provider.wallet.signTransaction(transaction);
    const signature = await provider.connection.sendRawTransaction(signed.serialize(), {
      skipPreflight: true,
    });
    const result = await provider.connection.confirmTransaction({ signature, ...blockhash }, "confirmed");
    assert.deepEqual(result.value.err, { InstructionError: [0, { Custom: code }] });
  }

  const base = { successorCommitment: SUCCESSOR_COMMITMENT, migrationKeyHash: TEST_KEY_HASH, rotations: "0", migratedBySuccessor: false };

  await t.test("initialize stores the genesis and the v3 commitments", async () => {
    await program.methods.initialize(new anchor.BN(42), genesis, SUCCESSOR_COMMITMENT, TEST_KEY_HASH).accountsStrict({
      headAccount, authority, systemProgram: SystemProgram.programId,
    }).rpc();
    assert.deepEqual(await state(), { seq: "42", head: genesis, authority: authority.toBase58(), ...base });
  });

  await t.test("exact successor advances the head", async () => {
    await program.methods.advance(new anchor.BN(43), genesis, next).accountsStrict({
      headAccount, authority,
    }).rpc();
    assert.deepEqual(await state(), { seq: "43", head: next, authority: authority.toBase58(), ...base });
  });

  await t.test("a skipped sequence is refused without changing state", async () => {
    const before = await state();
    await refused(program.methods.advance(new anchor.BN(45), next, other).accountsStrict({
      headAccount, authority,
    }), 6000);
    assert.deepEqual(await state(), before);
  });

  await t.test("a mismatched predecessor is refused without changing state", async () => {
    const before = await state();
    await refused(program.methods.advance(new anchor.BN(44), genesis, other).accountsStrict({
      headAccount, authority,
    }), 6001);
    assert.deepEqual(await state(), before);
  });

  await t.test("another signer cannot advance the head", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    await refused(program.methods.advance(new anchor.BN(44), next, other).accountsStrict({
      headAccount, authority: stranger.publicKey,
    }), 2001, [stranger]);
    assert.deepEqual(await state(), before);
  });

  const rotated = Keypair.generate();
  await t.test("rotation hands authority over and the old authority is refused", async () => {
    await program.methods.rotateAuthority(rotated.publicKey).accountsStrict({
      headAccount, authority,
    }).rpc();
    const after = await state();
    assert.equal(after.authority, rotated.publicKey.toBase58());
    assert.equal(after.rotations, "1");
    await program.methods.advance(new anchor.BN(44), next, other).accountsStrict({
      headAccount, authority: rotated.publicKey,
    }).signers([rotated]).rpc();
    assert.equal((await state()).seq, "44");
    const before = await state();
    await refused(program.methods.advance(new anchor.BN(45), other, genesis).accountsStrict({
      headAccount, authority,
    }), 2001);
    assert.deepEqual(await state(), before);
  });

  const migrated = Keypair.generate();
  await t.test("an unstaged migration is refused", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    await refused(program.methods.migrateBySuccessor(TEST_SECRET, NEXT_SUCCESSOR, NEXT_KEY_HASH).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6003, [stranger]);
    assert.deepEqual(await state(), before);
  });

  await t.test("the round-2 attack is refused: the published key opens nothing", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    const asSecret = PUBLISHED_PUBKEY;
    const commit = migrationCommit(asSecret, migrated.publicKey, NEXT_SUCCESSOR, NEXT_KEY_HASH, headAccount, before.rotations);
    await program.methods.commitMigration(commit, migrated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    await refused(program.methods.migrateBySuccessor(asSecret, NEXT_SUCCESSOR, NEXT_KEY_HASH).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6002, [stranger]);
    const after = await state();
    assert.equal(after.authority, before.authority);
    assert.equal(after.migratedBySuccessor, false);
  });

  await t.test("successor migration: commit, reveal, authority moves, commitments rotate", async () => {
    const stranger = Keypair.generate();
    const before = await state();
    const commit = migrationCommit(TEST_SECRET, migrated.publicKey, NEXT_SUCCESSOR, NEXT_KEY_HASH, headAccount, before.rotations);
    await program.methods.commitMigration(commit, migrated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    await program.methods.migrateBySuccessor(TEST_SECRET, NEXT_SUCCESSOR, NEXT_KEY_HASH).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    const after = await state();
    assert.equal(after.authority, migrated.publicKey.toBase58());
    assert.equal(after.rotations, "2");
    assert.equal(after.migratedBySuccessor, true);
    assert.deepEqual(after.successorCommitment, NEXT_SUCCESSOR);
    assert.deepEqual(after.migrationKeyHash, NEXT_KEY_HASH);
    await program.methods.advance(new anchor.BN(45), other, genesis).accountsStrict({
      headAccount, authority: migrated.publicKey,
    }).signers([migrated]).rpc();
    assert.equal((await state()).seq, "45");
  });

  await t.test("a replayed migration secret is refused", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    const commit = migrationCommit(TEST_SECRET, rotated.publicKey, NEXT_SUCCESSOR, NEXT_KEY_HASH, headAccount, before.rotations);
    await program.methods.commitMigration(commit, rotated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    await refused(program.methods.migrateBySuccessor(TEST_SECRET, NEXT_SUCCESSOR, NEXT_KEY_HASH).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6002, [stranger]);
    assert.equal((await state()).authority, before.authority);
  });
});
