// Unit tests for the Tron anchor specimen, run by TronBox's
// test runner in its EVM mode against a local anvil instance
// (see validate.sh and the README for the executed grade this
// establishes). The EVM specimen's cases, plus the wave-3
// authority lifecycle: rotation, successor migration, and the
// wrong-preimage refusal.
const EvmHeadSpecimen = artifacts.require('EvmHeadSpecimen');
const GENESIS = '0x' + (42).toString(16).padStart(64, '0');
const NEXT = '0x' + (43).toString(16).padStart(64, '0');
// The specimens' shared post-quantum successor (SLH-DSA-SHA2-128s,
// SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01).
const SUCCESSOR_PUBKEY = '0x888c2c2b9dc1857299a4958183385807901f1ba6c4882cd33068a4c585b5977a';
const SUCCESSOR_COMMITMENT = '0x88b61e45ed9d2be98a2e44a6d09f64b2ddd03899f6798335a63f36411e432e61';
const NEW_AUTH = '0x000000000000000000000000000000000000cafe';
const MIGRATED_AUTH = '0x000000000000000000000000000000000000d00d';

async function asAccount(contract, address, fn) {
  const { ethers } = require('ethers');
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  await provider.send('anvil_impersonateAccount', [address]);
  await provider.send('anvil_setBalance', [address, '0xDE0B6B3A7640000']);
  const signer = await provider.getSigner(address);
  return fn(new ethers.Contract(contract.address, EvmHeadSpecimen.abi, signer));
}

contract('EvmHeadSpecimen', (accounts) => {
  it('stores the genesis head and the successor commitment at deployment', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
    assert.equal(await c.successorCommitment(), SUCCESSOR_COMMITMENT);
  });
  it('advances on the exact successor', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    await c.advance(8, GENESIS, NEXT);
    assert.equal((await c.seq()).toString(), '8');
    assert.equal(await c.head(), NEXT);
  });
  it('refuses a skipped sequence and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    try { await c.advance(9, GENESIS, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-matching prev and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    try { await c.advance(8, NEXT, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-authority caller', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    let refused = false;
    try {
      await asAccount(c, '0x000000000000000000000000000000000000bEEF',
        (asAttacker) => asAttacker.advance(8, GENESIS, NEXT));
    } catch (e) { refused = true; }
    assert.isTrue(refused, 'non-authority advance accepted');
    assert.equal(await c.head(), GENESIS);
  });
  it('rotation hands authority over and the old authority is refused', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    await c.rotateAuthority(NEW_AUTH);
    assert.equal((await c.authority()).toLowerCase(), NEW_AUTH);
    assert.equal((await c.rotations()).toString(), '1');
    let refused = false;
    try { await c.advance(8, GENESIS, NEXT); } catch (e) { refused = true; }
    assert.isTrue(refused, 'old authority still advances after rotation');
    await asAccount(c, NEW_AUTH, (asNew) => asNew.advance(8, GENESIS, NEXT));
    assert.equal(await c.head(), NEXT);
  });
  it('successor migration binds the preimage and hands authority over', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    await c.migrateBySuccessor(SUCCESSOR_PUBKEY, MIGRATED_AUTH);
    assert.equal((await c.authority()).toLowerCase(), MIGRATED_AUTH);
    assert.isTrue(await c.migratedBySuccessor());
    await asAccount(c, MIGRATED_AUTH, (asNew) => asNew.advance(8, GENESIS, NEXT));
    assert.equal(await c.head(), NEXT);
  });
  it('refuses a successor migration with the wrong preimage', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT);
    const wrong = '0x000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f';
    try { await c.migrateBySuccessor(wrong, MIGRATED_AUTH); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal((await c.authority()).toLowerCase(), accounts[0].toLowerCase());
    assert.isFalse(await c.migratedBySuccessor());
  });
});
