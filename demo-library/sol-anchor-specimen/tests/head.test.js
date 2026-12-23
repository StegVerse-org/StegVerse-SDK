const assert = require("node:assert/strict");
const { test } = require("node:test");
const anchor = require("@anchor-lang/core");
const { Keypair, PublicKey, SystemProgram } = require("@solana/web3.js");
const idl = require("../target/idl/sol_anchor_specimen.json");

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

  await t.test("initialize stores the genesis", async () => {
    await program.methods.initialize(new anchor.BN(42), genesis).accountsStrict({
      headAccount, authority, systemProgram: SystemProgram.programId,
    }).rpc();
    assert.deepEqual(await state(), { seq: "42", head: genesis, authority: authority.toBase58() });
  });

  await t.test("exact successor advances the head", async () => {
    await program.methods.advance(new anchor.BN(43), genesis, next).accountsStrict({
      headAccount, authority,
    }).rpc();
    assert.deepEqual(await state(), { seq: "43", head: next, authority: authority.toBase58() });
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
});
