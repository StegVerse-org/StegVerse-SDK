// Unit tests for the Tron anchor specimen, run by TronBox's
// test runner in its EVM mode against a local anvil instance
// (see validate.sh and the README for the executed grade this
// establishes). The EVM specimen's cases, with the v3 authority
// lifecycle: rotation, the commit-reveal successor migration,
// the round-2 published-key attack refused, and replay refused.
const EvmHeadSpecimen = artifacts.require('EvmHeadSpecimen');
const GENESIS = '0x' + (42).toString(16).padStart(64, '0');
const NEXT = '0x' + (43).toString(16).padStart(64, '0');
// The specimens' v3 post-quantum successor (SLH-DSA-SHA2-128s,
// SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02): only the
// SHA-256 commitment is bound here.
const SUCCESSOR_COMMITMENT = '0x31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab';
const MIGRATION_KEY_HASH = '0x161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc';
// Test-local migration secrets for the flow tests.
const { ethers } = require('ethers');
const TEST_SECRET = ethers.encodeBytes32String('stegverse v3 test migration key');
const TEST_NEXT_SECRET = ethers.encodeBytes32String('stegverse v3 test next key v2');
const TEST_KEY_HASH = ethers.sha256(TEST_SECRET);
const NEXT_KEY_HASH = ethers.sha256(TEST_NEXT_SECRET);
const NEXT_SUCCESSOR = '0x' + (0xBEEF).toString(16).padStart(64, '0');
// The v2 successor's PUBLISHED public key — the round-2 attack
// presents exactly this value.
const PUBLISHED_PUBKEY = '0x888c2c2b9dc1857299a4958183385807901f1ba6c4882cd33068a4c585b5977a';
const NEW_AUTH = '0x000000000000000000000000000000000000cafe';
const MIGRATED_AUTH = '0x000000000000000000000000000000000000d00d';

async function asAccount(contract, address, fn) {
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  await provider.send('anvil_impersonateAccount', [address]);
  await provider.send('anvil_setBalance', [address, '0xDE0B6B3A7640000']);
  const signer = await provider.getSigner(address);
  return fn(new ethers.Contract(contract.address, EvmHeadSpecimen.abi, signer));
}

async function migrationCommit(contract, secret, newAuth, nextSucc, nextKeyHash) {
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  const chainId = (await provider.getNetwork()).chainId;
  const rotations = await contract.rotations();
  return ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ['bytes32', 'address', 'bytes32', 'bytes32', 'uint256', 'address', 'uint256'],
    [secret, newAuth, nextSucc, nextKeyHash, chainId, contract.address, rotations]));
}

contract('EvmHeadSpecimen', (accounts) => {
  it('stores the genesis head and the v3 commitments at deployment', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
    assert.equal(await c.successorCommitment(), SUCCESSOR_COMMITMENT);
    assert.equal(await c.migrationKeyHash(), MIGRATION_KEY_HASH);
  });
  it('advances on the exact successor', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    await c.advance(8, GENESIS, NEXT);
    assert.equal((await c.seq()).toString(), '8');
    assert.equal(await c.head(), NEXT);
  });
  it('refuses a skipped sequence and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    try { await c.advance(9, GENESIS, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-matching prev and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    try { await c.advance(8, NEXT, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-authority caller', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    let refused = false;
    try {
      await asAccount(c, '0x000000000000000000000000000000000000bEEF',
        (asAttacker) => asAttacker.advance(8, GENESIS, NEXT));
    } catch (e) { refused = true; }
    assert.isTrue(refused, 'non-authority advance accepted');
    assert.equal(await c.head(), GENESIS);
  });
  it('rotation hands authority over and the old authority is refused', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH);
    await c.rotateAuthority(NEW_AUTH);
    assert.equal((await c.authority()).toLowerCase(), NEW_AUTH);
    assert.equal((await c.rotations()).toString(), '1');
    let refused = false;
    try { await c.advance(8, GENESIS, NEXT); } catch (e) { refused = true; }
    assert.isTrue(refused, 'old authority still advances after rotation');
    await asAccount(c, NEW_AUTH, (asNew) => asNew.advance(8, GENESIS, NEXT));
    assert.equal(await c.head(), NEXT);
  });
  it('refuses the round-2 attack: the published successor key opens nothing', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, TEST_KEY_HASH);
    const asSecret = '0x' + PUBLISHED_PUBKEY.slice(2, 66);
    const commit = await migrationCommit(c, asSecret, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    await c.commitMigration(commit);
    try {
      await c.migrateBySuccessor(asSecret, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
      assert.fail('accepted');
    } catch (e) { /* refused */ }
    assert.equal((await c.authority()).toLowerCase(), accounts[0].toLowerCase());
    assert.isFalse(await c.migratedBySuccessor());
  });
  it('successor migration: commit, reveal, authority moves, commitments rotate', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, TEST_KEY_HASH);
    const commit = await migrationCommit(c, TEST_SECRET, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    await c.commitMigration(commit);
    await c.migrateBySuccessor(TEST_SECRET, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    assert.equal((await c.authority()).toLowerCase(), MIGRATED_AUTH);
    assert.isTrue(await c.migratedBySuccessor());
    assert.equal(await c.successorCommitment(), NEXT_SUCCESSOR);
    assert.equal(await c.migrationKeyHash(), NEXT_KEY_HASH);
    await asAccount(c, MIGRATED_AUTH, (asNew) => asNew.advance(8, GENESIS, NEXT));
    assert.equal(await c.head(), NEXT);
  });
  it('refuses a replayed migration secret', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, TEST_KEY_HASH);
    const commit = await migrationCommit(c, TEST_SECRET, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    await c.commitMigration(commit);
    await c.migrateBySuccessor(TEST_SECRET, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    const commit2 = await migrationCommit(c, TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    await c.commitMigration(commit2);
    try {
      await c.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
      assert.fail('accepted');
    } catch (e) { /* refused */ }
    assert.equal((await c.authority()).toLowerCase(), MIGRATED_AUTH);
  });
  it('refuses a reveal that departs from the staged terms', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS, SUCCESSOR_COMMITMENT, TEST_KEY_HASH);
    const commit = await migrationCommit(c, TEST_SECRET, MIGRATED_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
    await c.commitMigration(commit);
    try {
      await c.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH);
      assert.fail('accepted');
    } catch (e) { /* refused */ }
    assert.equal((await c.authority()).toLowerCase(), accounts[0].toLowerCase());
  });
});
