#!/usr/bin/env node
/*
 * work_product_leg.js — reference implementation of the work-product anchor leg
 * (DOOR__CONVERSION__10, as amended 01–05), proof-of-shape form.
 *
 * The owner's whole part is one act: submit the media file.
 * The automation does everything else: derives the snippet, encrypts the full
 * segment, builds the canonical manifest, computes the anchor payload the door
 * would stage, and holds the key in custody. The replayer's whole part is the
 * owner's named acts; on their receipted accomplishment the key releases, and
 * every replay is receipted with its per-replay compensation to the owner.
 *
 * Demo boundaries (stated, not hidden): the acts ledger stands in for the
 * published chains; the custody file stands in for SKAP sealed custody; key
 * delivery writes to a local outbox standing in for StegMessage; the anchor
 * payload is computed against the published AC head but NOT issued — issuance
 * runs through the standing establishment loop (DOOR__CONVERSION__06).
 */
'use strict';
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const sha256 = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
const canon = (o) => {
  if (o === null || typeof o !== 'object') return JSON.stringify(o);
  if (Array.isArray(o)) return '[' + o.map(canon).join(',') + ']';
  return '{' + Object.keys(o).sort().map((k) => JSON.stringify(k) + ':' + canon(o[k])).join(',') + '}';
};
const digestOf = (o) => sha256(Buffer.from(canon(o), 'utf8'));
const foldHash = (prev, entryMinusHash) => sha256(Buffer.from(prev + '\n' + canon(entryMinusHash), 'utf8'));

function ledgerAppend(file, fields) {
  const entries = fs.existsSync(file) ? fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];
  const prev = entries.length ? entries[entries.length - 1].hash : 'GENESIS';
  const e = { seq: entries.length + 1, prev, ...fields };
  e.hash = foldHash(prev, e);
  fs.appendFileSync(file, JSON.stringify(e) + '\n');
  return e;
}
function ledgerVerify(file) {
  if (!fs.existsSync(file)) return { verdict: 'MATCH', entries: 0 };
  const entries = fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l));
  let prev = 'GENESIS';
  for (const e of entries) {
    const { hash, ...rest } = e;
    if (e.prev !== prev || foldHash(prev, rest) !== hash) return { verdict: 'MISMATCH', entries: entries.length, at: e.seq };
    prev = hash;
  }
  return { verdict: 'MATCH', entries: entries.length, terminal: prev };
}

function cmdSubmit(mediaPath, defaultsPath, outDir) {
  const defaults = JSON.parse(fs.readFileSync(defaultsPath, 'utf8'));
  fs.mkdirSync(outDir, { recursive: true });
  const media = fs.readFileSync(mediaPath);
  const plainSha = sha256(media);
  // 1. Snippet derivation (the automation cuts the intro; the owner cuts nothing)
  const snippetPath = path.join(outDir, 'snippet.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', mediaPath, '-t', String(defaults.snippet_seconds), '-c', 'copy', snippetPath]);
  const snippet = fs.readFileSync(snippetPath);
  // 2. Full segment encryption (AES-256-GCM; key to custody, never in the manifest)
  const key = crypto.randomBytes(32);
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const enc = Buffer.concat([cipher.update(media), cipher.final()]);
  const tag = cipher.getAuthTag();
  const sealedPath = path.join(outDir, 'full-segment.sealed');
  fs.writeFileSync(sealedPath, enc);
  // 3. Custody (demo stand-in for SKAP sealed custody: released only by the release act)
  const workId = 'WP-' + plainSha.slice(0, 12);
  fs.writeFileSync(path.join(outDir, 'custody.json'), JSON.stringify({
    work_id: workId, custody_form: 'DEMO_STANDIN_FOR_SKAP_SEALED', key_b64: key.toString('base64'),
  }, null, 2));
  // 4. The canonical manifest (attribution binds the submitter's NodeID; terms from standing defaults)
  const manifest = {
    schema: 'stegverse.work-product-manifest/v1',
    work: { id: workId, title: path.basename(mediaPath), media_sha256: plainSha, media_size: media.length },
    owner: { nodeid: defaults.owner_nodeid, attribution: defaults.attribution || defaults.owner_nodeid },
    segments: {
      snippet: { role: 'intro', free_replay: true, size: snippet.length, sha256: sha256(snippet), seconds: defaults.snippet_seconds },
      full: { role: 'full-segment', sealed: true, cipher: 'aes-256-gcm', iv_b64: iv.toString('base64'), tag_b64: tag.toString('base64'),
              sealed_size: enc.length, sealed_sha256: sha256(enc), plaintext_sha256: plainSha },
    },
    rights: {
      acts_required: defaults.acts_required,
      per_replay_compensation_steg: defaults.per_replay_compensation_steg,
      proceeds_nodeid: defaults.owner_nodeid,
      terms: 'Replay capability only; ownership does not transfer. The capability is retained once the named acts stand accomplished.',
    },
  };
  manifest.manifest_digest = digestOf(manifest);
  fs.writeFileSync(path.join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 2));
  // 5. The anchor payload the door would stage (computed against the published AC head; NOT issued here)
  const AC_HEAD = { seq: 370, hash: '66d14f9ea26311ea30cf21b0159ab463fed5c177c77a1a84c2bfbeb173c54d1b' };
  const staged = { seq: AC_HEAD.seq + 1, prev_hash: AC_HEAD.hash, kind: 'work-product', digest: manifest.manifest_digest,
                   owner_nodeid: defaults.owner_nodeid, payment: 'NONE' };
  staged.entry_hash_preview = foldHash(AC_HEAD.hash, staged);
  fs.writeFileSync(path.join(outDir, 'anchor-payload-preview.json'), JSON.stringify(staged, null, 2));
  console.log(JSON.stringify({ submitted: workId, manifest_digest: manifest.manifest_digest, snippet_sha256: manifest.segments.snippet.sha256,
                               sealed_sha256: manifest.segments.full.sealed_sha256, anchor_seq_preview: staged.seq }, null, 2));
}

function loadManifest(dir) { return JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8')); }

function cmdAccomplish(dir, replayer, actKind, amountSteg) {
  const m = loadManifest(dir);
  const e = ledgerAppend(path.join(dir, 'acts.jsonl'), {
    kind: 'act_accomplished', work_id: m.work.id, manifest_digest: m.manifest_digest,
    replayer_nodeid: replayer, act: { kind: actKind, amount_steg: Number(amountSteg), rail: 'SCRATCH' },
  });
  console.log(JSON.stringify({ act_receipt: e.hash, seq: e.seq }, null, 2));
}

function actsSatisfied(dir, m, replayer) {
  const file = path.join(dir, 'acts.jsonl');
  if (!fs.existsSync(file)) return false;
  const acts = fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l))
    .filter((a) => a.kind === 'act_accomplished' && a.replayer_nodeid === replayer && a.manifest_digest === m.manifest_digest);
  return m.rights.acts_required.every((req) => acts.some((a) => a.act.kind === req.kind && a.act.amount_steg >= req.amount_steg));
}

function cmdRelease(dir, replayer) {
  const m = loadManifest(dir);
  if (!actsSatisfied(dir, m, replayer)) {
    console.log(JSON.stringify({ released: false, predicate: 'ACTS_NOT_ACCOMPLISHED' }, null, 2));
    process.exitCode = 3; return;
  }
  const custody = JSON.parse(fs.readFileSync(path.join(dir, 'custody.json'), 'utf8'));
  const outbox = path.join(dir, 'outbox'); fs.mkdirSync(outbox, { recursive: true });
  const keyFile = path.join(outbox, `key-${replayer}.json`);
  fs.writeFileSync(keyFile, JSON.stringify({ work_id: m.work.id, manifest_digest: m.manifest_digest, key_b64: custody.key_b64 }, null, 2));
  const e = ledgerAppend(path.join(dir, 'releases.jsonl'), {
    kind: 'key_released', work_id: m.work.id, manifest_digest: m.manifest_digest, to_nodeid: replayer,
    against: 'acts.jsonl (verified in the act)',
  });
  console.log(JSON.stringify({ released: true, release_receipt: e.hash, delivered_to: keyFile }, null, 2));
}

function cmdReplay(dir, replayer, keyFile, outFile) {
  const m = loadManifest(dir);
  const releases = path.join(dir, 'releases.jsonl');
  const released = fs.existsSync(releases) && fs.readFileSync(releases, 'utf8')
    .split('\n').filter(Boolean).map((l) => JSON.parse(l))
    .some((r) => r.kind === 'key_released' && r.to_nodeid === replayer && r.manifest_digest === m.manifest_digest);
  if (!released || !keyFile || !fs.existsSync(keyFile)) {
    console.log(JSON.stringify({ replayed: false, predicate: 'KEY_NOT_RELEASED' }, null, 2));
    process.exitCode = 3; return;
  }
  const key = Buffer.from(JSON.parse(fs.readFileSync(keyFile, 'utf8')).key_b64, 'base64');
  const sealed = fs.readFileSync(path.join(dir, 'full-segment.sealed'));
  let plain;
  try {
    const d = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(m.segments.full.iv_b64, 'base64'));
    d.setAuthTag(Buffer.from(m.segments.full.tag_b64, 'base64'));
    plain = Buffer.concat([d.update(sealed), d.final()]);
  } catch (_) {
    console.log(JSON.stringify({ replayed: false, predicate: 'FULL_SEGMENT_INTEGRITY' }, null, 2));
    process.exitCode = 4; return;
  }
  if (sha256(plain) !== m.segments.full.plaintext_sha256) {
    console.log(JSON.stringify({ replayed: false, predicate: 'FULL_SEGMENT_INTEGRITY' }, null, 2));
    process.exitCode = 4; return;
  }
  fs.writeFileSync(outFile, plain);
  const e = ledgerAppend(path.join(dir, 'replays.jsonl'), {
    kind: 'replay', work_id: m.work.id, manifest_digest: m.manifest_digest, replayer_nodeid: replayer,
    compensation_steg: m.rights.per_replay_compensation_steg, proceeds_nodeid: m.rights.proceeds_nodeid,
  });
  console.log(JSON.stringify({ replayed: true, replay_receipt: e.hash, compensation_steg: e.compensation_steg, out: outFile }, null, 2));
}

function cmdVerify(dir) {
  const m = loadManifest(dir);
  const { manifest_digest, ...rest } = m;
  const out = {
    manifest_digest_recomputes: digestOf(rest) === manifest_digest,
    snippet_hash_matches: sha256(fs.readFileSync(path.join(dir, 'snippet.mp4'))) === m.segments.snippet.sha256,
    sealed_hash_matches: sha256(fs.readFileSync(path.join(dir, 'full-segment.sealed'))) === m.segments.full.sealed_sha256,
    acts_ledger: ledgerVerify(path.join(dir, 'acts.jsonl')),
    releases_ledger: ledgerVerify(path.join(dir, 'releases.jsonl')),
    replays_ledger: ledgerVerify(path.join(dir, 'replays.jsonl')),
  };
  const replays = fs.existsSync(path.join(dir, 'replays.jsonl'))
    ? fs.readFileSync(path.join(dir, 'replays.jsonl'), 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];
  out.replays = replays.length;
  out.owner_compensation_total_steg = replays.reduce((s, r) => s + r.compensation_steg, 0);
  console.log(JSON.stringify(out, null, 2));
}

const [cmd, ...a] = process.argv.slice(2);
if (cmd === 'submit') cmdSubmit(a[0], a[1], a[2]);
else if (cmd === 'accomplish') cmdAccomplish(a[0], a[1], a[2], a[3]);
else if (cmd === 'release') cmdRelease(a[0], a[1]);
else if (cmd === 'replay') cmdReplay(a[0], a[1], a[2], a[3]);
else if (cmd === 'verify') cmdVerify(a[0]);
else { console.error('usage: submit|accomplish|release|replay|verify'); process.exit(2); }
