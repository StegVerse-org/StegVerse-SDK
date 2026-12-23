// Unit tests for the Tron anchor specimen, run by TronBox's
// test runner in its EVM mode against a local anvil instance
// (see validate.sh and the README for the executed grade this
// establishes). The same five refusal/acceptance cases the EVM
// specimen carries, plus the authority refusal the cured
// contract requires.
const EvmHeadSpecimen = artifacts.require('EvmHeadSpecimen');
const GENESIS = '0x' + (42).toString(16).padStart(64, '0');
const NEXT = '0x' + (43).toString(16).padStart(64, '0');
contract('EvmHeadSpecimen', (accounts) => {
  it('stores the genesis head at deployment', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS);
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
  });
  it('advances on the exact successor', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS);
    await c.advance(8, GENESIS, NEXT);
    assert.equal((await c.seq()).toString(), '8');
    assert.equal(await c.head(), NEXT);
  });
  it('refuses a skipped sequence and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS);
    try { await c.advance(9, GENESIS, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal((await c.seq()).toString(), '7');
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-matching prev and leaves state unchanged', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS);
    try { await c.advance(8, NEXT, NEXT); assert.fail('accepted'); }
    catch (e) { /* refused */ }
    assert.equal(await c.head(), GENESIS);
  });
  it('refuses a non-authority caller', async () => {
    const c = await EvmHeadSpecimen.new(7, GENESIS);
    // The TronBox EVM-mode runner signs every call with the
    // configured key, so a second caller is produced by
    // impersonating an arbitrary address on the local node and
    // driving the same ABI through ethers.
    const { ethers } = require('ethers');
    const provider = new ethers.JsonRpcProvider('http://127.0.0.1:8545');
    const attacker = '0x000000000000000000000000000000000000bEEF';
    await provider.send('anvil_impersonateAccount', [attacker]);
    await provider.send('anvil_setBalance', [attacker, '0xDE0B6B3A7640000']);
    const asAttacker = new ethers.Contract(c.address, EvmHeadSpecimen.abi, await provider.getSigner(attacker));
    let refused = false;
    try { await asAttacker.advance(8, GENESIS, NEXT); } catch (e) { refused = true; }
    assert.isTrue(refused, 'non-authority advance accepted');
    assert.equal(await c.head(), GENESIS);
  });
});
