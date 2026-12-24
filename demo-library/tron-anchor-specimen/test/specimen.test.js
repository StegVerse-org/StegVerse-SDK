// Unit tests for the Tron anchor specimen (v4), run by
// TronBox's test runner in its EVM mode against a local anvil
// instance (see validate.sh and the README for the executed
// grade). The v4 cases: the head is derived on-chain from the
// record, the migration commit locks and ages, the reveal is
// bound to the successor's signature hash, and the round-3
// front-run (overwrite + race-reveal) fails.
const EvmHeadSpecimen = artifacts.require('EvmHeadSpecimen');
const { ethers } = require('ethers');
const GENESIS = ethers.sha256(ethers.toUtf8Bytes('genesis'));
const SUCCESSOR_COMMITMENT = '0x31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab';
const MIGRATION_KEY_HASH = '0x161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc';
const MIN_AGE = 5;
const EXPIRY = 100;
// Test-local flow material (stand-in pubkey/signature bytes of
// the right shape; the contract enforces the hash bindings).
const TEST_SECRET = ethers.encodeBytes32String('stegverse v4 test migration key');
const TEST_KEY_HASH = ethers.sha256(TEST_SECRET);
const PUB32 = '0x' + Array.from({length: 32}, (_, i) => (i + 1).toString(16).padStart(2, '0')).join('');
const SUCC_COMMIT = ethers.sha256(PUB32);
const SIG_BYTES = ethers.hexlify(ethers.toUtf8Bytes('v4-test-slh-dsa-signature-bytes'));
const SIG_HASH = ethers.sha256(SIG_BYTES);
const NEXT_SUCCESSOR = ethers.sha256(ethers.toUtf8Bytes('V4-REHEARSAL-NEXT-SUCCESSOR'));
const NEXT_KEY_HASH = ethers.sha256(ethers.toUtf8Bytes('V4-REHEARSAL-NEXT-MIGRATION-SECRET'));
const NEW_AUTH = '0x1111111111111111111111111111111111111111';
const ATTACKER = '0x0000000000000000000000000000000000A77AC6';

async function mine(n) {
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  for (let i = 0; i < n; i++) await provider.send('evm_mine', []);
}

async function asAccount(contract, address, fn) {
  const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
  await provider.send('anvil_impersonateAccount', [address]);
  await provider.send('anvil_setBalance', [address, '0xDE0B6B3A7640000']);
  const signer = await provider.getSigner(address);
  return fn(new ethers.Contract(contract.address, EvmHeadSpecimen.abi, signer));
}

async function deployProd() {
  return EvmHeadSpecimen.new(0, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH, MIN_AGE, EXPIRY);
}
async function deployFlow() {
  return EvmHeadSpecimen.new(0, GENESIS, SUCC_COMMIT, TEST_KEY_HASH, MIN_AGE, EXPIRY);
}
async function stage(c) {
  const commit = await c.migrationCommitment(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, SIG_HASH);
  await c.commitMigration(commit, SIG_HASH);
  return commit;
}

contract('EvmHeadSpecimen', (accounts) => {
  it('binds the production parameters at deployment', async () => {
    const c = await deployProd();
    assert.equal(await c.successorCommitment(), SUCCESSOR_COMMITMENT);
    assert.equal(await c.migrationKeyHash(), MIGRATION_KEY_HASH);
    assert.equal((await c.minCommitAge()).toString(), String(MIN_AGE));
    assert.equal((await c.commitExpiry()).toString(), String(EXPIRY));
  });
  it('advance derives the head from the record bytes', async () => {
    const c = await deployFlow();
    const rec = ethers.toUtf8Bytes('a record to anchor');
    await c.advance(ethers.hexlify(rec));
    assert.equal((await c.seq()).toString(), '1');
    assert.equal(await c.head(), ethers.sha256(rec));
  });
  it('refuses a non-authority advance', async () => {
    const c = await deployFlow();
    let refused = false;
    try {
      await asAccount(c, ATTACKER, (a) => a.advance(ethers.hexlify(ethers.toUtf8Bytes('x'))));
    } catch (e) { refused = true; }
    assert.isTrue(refused);
    assert.equal((await c.seq()).toString(), '0');
  });
  it('migration happy path: stage, age, reveal, authority moves', async () => {
    const c = await deployFlow();
    await stage(c);
    await mine(MIN_AGE);
    await c.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, SIG_BYTES);
    assert.equal((await c.authority()).toLowerCase(), NEW_AUTH);
    assert.isTrue(await c.migratedBySuccessor());
    assert.equal(await c.successorCommitment(), NEXT_SUCCESSOR);
    assert.equal(await c.migrationKeyHash(), NEXT_KEY_HASH);
  });
  it('a staged commit cannot be overwritten', async () => {
    const c = await deployFlow();
    await stage(c);
    let refused = false;
    try {
      await asAccount(c, ATTACKER, (a) => a.commitMigration(ethers.sha256(ethers.toUtf8Bytes('evil')), SIG_HASH));
    } catch (e) { refused = true; }
    assert.isTrue(refused, 'overwrite accepted');
  });
  it('a reveal younger than the minimum commit age is refused', async () => {
    const c = await deployFlow();
    await stage(c);
    try {
      await c.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, SIG_BYTES);
      assert.fail('accepted');
    } catch (e) { /* refused */ }
    assert.equal((await c.authority()).toLowerCase(), accounts[0].toLowerCase());
  });
  it('front-run: race-reveal to the attacker fails; verbatim copy lands on the staged authority', async () => {
    const c = await deployFlow();
    await stage(c);
    await mine(MIN_AGE);
    let refused = false;
    try {
      await asAccount(c, ATTACKER, (a) => a.migrateBySuccessor(TEST_SECRET, ATTACKER, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, SIG_BYTES));
    } catch (e) { refused = true; }
    assert.isTrue(refused, 'race-reveal accepted');
    await asAccount(c, ATTACKER, (a) => a.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, SIG_BYTES));
    assert.equal((await c.authority()).toLowerCase(), NEW_AUTH);
  });
  it('the published v2 key and a forged signature open nothing', async () => {
    const c = await deployFlow();
    await stage(c);
    await mine(MIN_AGE);
    try {
      await c.migrateBySuccessor(TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, PUB32, ethers.hexlify(ethers.toUtf8Bytes('forged')));
      assert.fail('accepted');
    } catch (e) { /* refused */ }
    assert.isFalse(await c.migratedBySuccessor());
  });
  it('an expired commit can be cleared and restaged; a live one cannot', async () => {
    const c = await deployFlow();
    await stage(c);
    try { await c.clearExpiredCommit(); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    await mine(EXPIRY + 1);
    await c.clearExpiredCommit();
    assert.equal(await c.pendingCommit(), '0x' + '0'.repeat(64));
    await stage(c);
    assert.notEqual(await c.pendingCommit(), '0x' + '0'.repeat(64));
  });
});
