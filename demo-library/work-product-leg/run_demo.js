#!/usr/bin/env node
/* run_demo.js — end-to-end discharge rehearsal for the work-product leg.
 * Asserts, in order: one-act submission builds everything; the snippet is
 * free; replay without a released key is refused (KEY_NOT_RELEASED); the
 * named act accomplishes and receipts; the key releases against it; replay
 * with the key is byte-identical to the original; every replay receipts its
 * compensation to the owner; a tampered sealed segment fails integrity.
 * Writes demo-output.json with the full evidence. Exit 0 iff all pass. */
'use strict';
const { execFileSync, spawnSync } = require('child_process');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const HERE = __dirname;
const WORK = path.join(HERE, 'demo-run');
const LEG = path.join(HERE, 'work_product_leg.js');
const sha256 = (b) => crypto.createHash('sha256').update(b).digest('hex');
const run = (args) => spawnSync('node', [LEG, ...args], { encoding: 'utf8' });
const results = [];
const check = (name, ok, detail) => { results.push({ name, pass: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`); };

fs.rmSync(WORK, { recursive: true, force: true });
fs.mkdirSync(WORK, { recursive: true });
const media = path.join(WORK, 'scratch-media.mp4');
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc=duration=45:size=640x360:rate=30',
  '-f', 'lavfi', '-i', 'sine=frequency=440:duration=45', '-shortest', media]);
const defaults = path.join(WORK, 'owner-defaults.json');
fs.writeFileSync(defaults, JSON.stringify({
  owner_nodeid: 'NODE-DEMO-OWNER-0001', attribution: 'Demo Owner',
  snippet_seconds: 15,
  acts_required: [{ kind: 'payment', amount_steg: 1.0 }],
  per_replay_compensation_steg: 0.25,
}, null, 2));
const out = path.join(WORK, 'listing');

// 1. One act: submit.
let r = run(['submit', media, defaults, out]);
check('submit: one act builds manifest, snippet, sealed full segment, anchor payload', r.status === 0, (r.stdout || '').trim().split('\n')[1] || '');
const manifest = JSON.parse(fs.readFileSync(path.join(out, 'manifest.json'), 'utf8'));
// 2. Snippet is free and self-describing.
const probe = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'json', path.join(out, 'snippet.mp4')], { encoding: 'utf8' }));
check('snippet: derived by the automation, freely replayable', Number(probe.format.duration) <= 15.6, `duration ${probe.format.duration}s of 45s original`);
// 3. Replay without a key is refused.
r = run(['replay', out, 'NODE-DEMO-REPLAYER-0007', '', path.join(WORK, 'nope.mp4')]);
check('replay without key: refused', r.status === 3 && r.stdout.includes('KEY_NOT_RELEASED'), 'KEY_NOT_RELEASED');
// 4. Release before the acts is refused.
r = run(['release', out, 'NODE-DEMO-REPLAYER-0007']);
check('release before acts: refused', r.status === 3 && r.stdout.includes('ACTS_NOT_ACCOMPLISHED'), 'ACTS_NOT_ACCOMPLISHED');
// 5. The replayer accomplishes the owner's named act.
r = run(['accomplish', out, 'NODE-DEMO-REPLAYER-0007', 'payment', '1.0']);
check('act accomplished and receipted', r.status === 0 && r.stdout.includes('act_receipt'), '');
// 6. The key releases against the receipted act.
r = run(['release', out, 'NODE-DEMO-REPLAYER-0007']);
const keyFile = path.join(out, 'outbox', 'key-NODE-DEMO-REPLAYER-0007.json');
check('key released against the receipted acts', r.status === 0 && fs.existsSync(keyFile), '');
// 7. Replay with the key is byte-identical; compensation receipts per replay.
const replayed = path.join(WORK, 'replayed.mp4');
r = run(['replay', out, 'NODE-DEMO-REPLAYER-0007', keyFile, replayed]);
check('replay 1: full segment replays, byte-identical', r.status === 0 && sha256(fs.readFileSync(replayed)) === sha256(fs.readFileSync(media)), '');
r = run(['replay', out, 'NODE-DEMO-REPLAYER-0007', keyFile, replayed]);
check('replay 2: the retained capability persists (no re-accomplishment)', r.status === 0, '');
// 8. Tamper fails integrity.
const sealedPath = path.join(out, 'full-segment.sealed');
const sealed = fs.readFileSync(sealedPath); sealed[100] ^= 0xff; fs.writeFileSync(sealedPath, sealed);
r = run(['replay', out, 'NODE-DEMO-REPLAYER-0007', keyFile, replayed]);
check('tampered sealed segment: refused', r.status === 4 && r.stdout.includes('FULL_SEGMENT_INTEGRITY'), 'FULL_SEGMENT_INTEGRITY');
sealed[100] ^= 0xff; fs.writeFileSync(sealedPath, sealed);
// 9. Verify the whole state from the records.
r = run(['verify', out]);
const v = JSON.parse(r.stdout);
check('verify: manifest, hashes, ledgers all recompute', v.manifest_digest_recomputes && v.snippet_hash_matches && v.sealed_hash_matches &&
  v.acts_ledger.verdict === 'MATCH' && v.releases_ledger.verdict === 'MATCH' && v.replays_ledger.verdict === 'MATCH', '');
check('compensation: every replay receipted to the owner', v.replays === 2 && v.owner_compensation_total_steg === 0.5,
  `${v.replays} replays, ${v.owner_compensation_total_steg} Steg to ${manifest.rights.proceeds_nodeid}`);
const failed = results.filter((x) => !x.pass);
const summary = { demo: 'work-product-leg', manifest_digest: manifest.manifest_digest, checks: results,
                  verdict: failed.length ? 'FAIL' : 'PASS', passed: results.length - failed.length, total: results.length };
fs.writeFileSync(path.join(HERE, 'demo-output.json'), JSON.stringify(summary, null, 2));
console.log(`\n${summary.verdict}: ${summary.passed}/${summary.total} checks`);
process.exit(failed.length ? 1 : 0);
