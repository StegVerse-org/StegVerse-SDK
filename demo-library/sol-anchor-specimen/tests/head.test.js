const assert = require("node:assert/strict");
const { test } = require("node:test");
const anchor = require("@anchor-lang/core");
const { Keypair, PublicKey, SystemProgram } = require("@solana/web3.js");
const idl = require("../target/idl/sol_anchor_specimen.json");

// The specimens' shared post-quantum successor (SLH-DSA-SHA2-128s,
// SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01): the public key
// bytes and the SHA-256 commitment the initialize call binds.
const SUCCESSOR_PUBKEY = [136, 140, 44, 43, 157, 193, 133, 114, 153, 164, 149, 129, 131, 56, 88, 7, 144, 31, 27, 166, 196, 136, 44, 211, 48, 104, 164, 197, 133, 181, 151, 122];
const SUCCESSOR_COMMITMENT = [136, 182, 30, 69, 237, 157, 43, 233, 138, 46, 68, 166, 208, 159, 100, 178, 221, 208, 56, 153, 246, 121, 131, 53, 166, 63, 54, 65, 30, 67, 46, 97];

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

  const base = { successorCommitment: SUCCESSOR_COMMITMENT, rotations: "0", migratedBySuccessor: false };

  await t.test("initialize stores the genesis and the commitment", async () => {
    await program.methods.initialize(new anchor.BN(42), genesis, SUCCESSOR_COMMITMENT).accountsStrict({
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

  await t.test("a wrong successor preimage is refused without changing state", async () => {
    const before = await state();
    const stranger = Keypair.generate();
    await refused(program.methods.migrateBySuccessor(Buffer.from(Array(32).fill(9)), authority).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }), 6002, [stranger]);
    assert.deepEqual(await state(), before);
  });

  await t.test("successor migration hands authority over and stands marked", async () => {
    const stranger = Keypair.generate();
    const migrated = Keypair.generate();
    await program.methods.migrateBySuccessor(Buffer.from(SUCCESSOR_PUBKEY), migrated.publicKey).accountsStrict({
      headAccount, caller: stranger.publicKey,
    }).signers([stranger]).rpc();
    const after = await state();
    assert.equal(after.authority, migrated.publicKey.toBase58());
    assert.equal(after.rotations, "2");
    assert.equal(after.migratedBySuccessor, true);
    await program.methods.advance(new anchor.BN(45), other, genesis).accountsStrict({
      headAccount, authority: migrated.publicKey,
    }).signers([migrated]).rpc();
    assert.equal((await state()).seq, "45");
  });
});
