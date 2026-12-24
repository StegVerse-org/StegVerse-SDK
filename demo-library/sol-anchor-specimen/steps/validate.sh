#!/usr/bin/env bash
set -euo pipefail

# Name the failing stage in the run annotations: the folded
# dispatcher reports only the exit code, so the script itself
# surfaces where it died.
STAGE="toolchain setup"
trap 'echo "::error::sol-anchor-specimen validate failed at stage: $STAGE"' ERR

rust_version=1.94.0
anchor_version=1.1.2
solana_version=3.1.10
rustup toolchain install "$rust_version" --profile minimal
export RUSTUP_TOOLCHAIN="$rust_version"
export PATH="$HOME/.cargo/bin:$HOME/.avm/bin:$HOME/.local/share/solana/install/active_release/bin:$PATH"
cargo install --git https://github.com/solana-foundation/anchor --tag "v$anchor_version" avm --locked
avm install "$anchor_version"
avm use "$anchor_version"
avm solana install "$solana_version"
rustc --version
anchor --version
solana --version

work="$(mktemp -d "${RUNNER_TEMP:-/tmp}/sol-anchor-specimen.XXXXXXXX")"
validator_pid=""
cleanup() {
  if [[ -n "$validator_pid" ]]; then
    kill "$validator_pid" 2>/dev/null || true
    wait "$validator_pid" 2>/dev/null || true
  fi
  rm -rf "$work"
}
trap cleanup EXIT

mkdir "$work/specimen"
tar -C demo-library/sol-anchor-specimen --exclude=target --exclude=node_modules --exclude=.anchor \
  --exclude=test-ledger -cf - . | tar -C "$work/specimen" -xf -
cd "$work/specimen"
npm ci --ignore-scripts

solana-keygen new --no-bip39-passphrase --silent --outfile "$work/wallet.json"
solana-keygen new --no-bip39-passphrase --silent --outfile "$work/program.json"
mkdir -p target/deploy
cp "$work/program.json" target/deploy/sol_anchor_specimen-keypair.json
anchor keys sync
program_id="$(solana-keygen pubkey "$work/program.json")"

# anchor 1.1.2's IDL builder passes a literal "+{toolchain}"
# argument to cargo whenever RUSTUP_TOOLCHAIN is set in its
# environment (idl/src/build.rs in the anchor source), and rustup
# rejects it, failing every IDL build. The pinned toolchain is
# installed above; make it the rustup default and take the
# variable out of the environment before the anchor builds so
# the IDL step compiles under the same pinned toolchain.
rustup default "$rust_version" >/dev/null
unset RUSTUP_TOOLCHAIN

STAGE="first anchor build"
anchor build
first_hash="$(sha256sum target/deploy/sol_anchor_specimen.so | cut -d' ' -f1)"
rm -rf target
mkdir -p target/deploy
cp "$work/program.json" target/deploy/sol_anchor_specimen-keypair.json
STAGE="second anchor build"
anchor build
second_hash="$(sha256sum target/deploy/sol_anchor_specimen.so | cut -d' ' -f1)"
echo "First clean build SHA-256:  $first_hash"
echo "Second clean build SHA-256: $second_hash"
test "$first_hash" = "$second_hash"
echo "Reproducible build hashes match"

url="http://127.0.0.1:8899"
if solana cluster-version --url "$url" >/dev/null 2>&1; then
  echo "Refusing to use an existing local validator at $url" >&2
  exit 1
fi
STAGE="local validator startup"
solana-test-validator --reset --bind-address 127.0.0.1 --ledger "$work/ledger" >"$work/validator.log" 2>&1 &
validator_pid=$!
ready=false
for _ in $(seq 1 60); do
  if kill -0 "$validator_pid" 2>/dev/null && solana cluster-version --url "$url" >/dev/null 2>&1; then
    ready=true
    break
  fi
  if ! kill -0 "$validator_pid" 2>/dev/null; then break; fi
  sleep 1
done
if [[ "$ready" != true ]]; then
  cat "$work/validator.log"
  exit 1
fi
# Signer-resolving reads (solana program show) look for a default
# signer in the CLI config; the per-run wallet lives under $work and
# is passed by --keypair to airdrop/deploy, but show was called
# without one and died with "No default signer found" on the CI
# runner, where no default keypair exists. Register the per-run
# wallet as the config default for this run.
solana config set --keypair "$work/wallet.json" --url "$url" >/dev/null
STAGE="local airdrop"
solana airdrop 100 --url "$url" --keypair "$work/wallet.json"
echo "Payer balance after airdrop: $(solana balance --url "$url" --keypair "$work/wallet.json" || echo unknown)"
echo "Program binary size: $(stat -c%s target/deploy/sol_anchor_specimen.so) bytes"
STAGE="local program deploy"
deploy_ok=false
for attempt in 1 2; do
  STAGE="local program deploy attempt $attempt"
  if solana program deploy --url "$url" --keypair "$work/wallet.json" \
      --program-id "$work/program.json" target/deploy/sol_anchor_specimen.so \
      >"$work/deploy.$attempt.log" 2>&1; then
    deploy_ok=true
    cat "$work/deploy.$attempt.log"
    break
  fi
  echo "Deploy attempt $attempt failed; output:"
  tail -20 "$work/deploy.$attempt.log" || true
done
if [[ "$deploy_ok" != true ]]; then
  echo "::error::sol deploy failed after 2 attempts (static marker)"
  echo "Validator log tail:"
  tail -30 "$work/validator.log" || true
  msg="$(tail -6 "$work/deploy.2.log" 2>/dev/null | tr '\n' ' ' | sed 's/%/%25/g' | cut -c1-800 || true)"
  echo "::error::deploy output tail: $msg"
  vmsg="$(tail -4 "$work/validator.log" 2>/dev/null | tr '\n' ' ' | sed 's/%/%25/g' | cut -c1-500 || true)"
  echo "::error::validator log tail at deploy failure: $vmsg"
  exit 1
fi
echo "Local validator deployed program ID: $program_id"
STAGE="program show"
if ! solana program show --url "$url" "$program_id" >"$work/program-show.log" 2>&1; then
  echo "::error::program show failed after a successful deploy (static marker)"
  tail -20 "$work/program-show.log" || true
  smsg="$(tail -6 "$work/program-show.log" 2>/dev/null | tr '\n' ' ' | sed 's/%/%25/g' | cut -c1-800 || true)"
  echo "::error::program show output tail: $smsg"
  exit 1
fi
cat "$work/program-show.log"
export ANCHOR_PROVIDER_URL="$url" ANCHOR_WALLET="$work/wallet.json"
STAGE="specimen tests"
if ! npm test >"$work/npm-test.log" 2>&1; then
  tail -40 "$work/npm-test.log" || true
  msg="$(tail -8 "$work/npm-test.log" | tr '\n' ' ' | sed 's/%/%25/g' | cut -c1-800)"
  echo "::error::specimen tests failed; test output tail: $msg"
  exit 1
fi
cat "$work/npm-test.log"
