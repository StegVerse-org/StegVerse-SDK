#!/usr/bin/env bash
set -euo pipefail

cd demo-library/tron-anchor-specimen
tmp="$(mktemp -d)"
node_pid=""
cleanup() {
  if [[ -n "$node_pid" ]]; then
    kill "$node_pid" 2>/dev/null || true
    wait "$node_pid" 2>/dev/null || true
  fi
  rm -rf "$tmp"
}
trap cleanup EXIT

# Sameness: the vendored contract must hash to the EVM
# specimen's contract file. Until the EVM specimen has landed
# in this checkout the check prints the vendored hash and
# records itself PENDING in the run log; it is never silently
# passed.
vendored_hash="$(sha256sum contracts/EvmHeadSpecimen.sol | cut -d' ' -f1)"
echo "Vendored contract SHA-256: $vendored_hash"
evm_file="../evm-anchor-specimen/src/EvmHeadSpecimen.sol"
if [[ -f "$evm_file" ]]; then
  evm_hash="$(sha256sum "$evm_file" | cut -d' ' -f1)"
  echo "EVM specimen contract SHA-256: $evm_hash"
  [[ "$vendored_hash" == "$evm_hash" ]]
  echo "Sameness: MATCH"
else
  echo "Sameness: PENDING (EVM specimen not in this checkout; the vendored hash above is the comparison value)"
fi

# Toolchain: TronBox is pinned by package.json (4.13.0);
# Foundry is pinned exactly as in the EVM specimen's group
# and used only for its anvil local instance.
npm install --no-audit --no-fund
npx tronbox version
foundry_version="v1.3.1"
curl -fsSL --retry 3 "https://github.com/foundry-rs/foundry/releases/download/${foundry_version}/foundry_${foundry_version}_linux_amd64.tar.gz" -o "$tmp/foundry.tar.gz"
echo "baad3e1b06d6f310d210c93e95258a03d923fe610f8d0742138f2245f94abd7c  $tmp/foundry.tar.gz" | sha256sum -c -
tar -xzf "$tmp/foundry.tar.gz" -C "$tmp"
export PATH="$tmp:$PATH"

# Test leg, on a fresh build. TronBox's EVM test mode is its
# own local test route: it recompiles with the EVM
# configuration's solc and runs the suite against the local
# anvil instance. Running this leg before the Tron compile is
# deliberate: after a Tron compile, the build directory holds
# TVM artifacts, which an EVM node refuses at deployment.
anvil --silent --host 127.0.0.1 --port 8545 > /dev/null 2>&1 &
node_pid=$!
ready=false
for _ in {1..100}; do
  kill -0 "$node_pid"
  if [[ "$(cast chain-id --rpc-url http://127.0.0.1:8545 2>/dev/null || true)" == "31337" ]]; then
    ready=true
    break
  fi
  sleep 0.1
done
[[ "$ready" == true ]]
npx tronbox test --evm --compile-all
kill "$node_pid" 2>/dev/null || true
wait "$node_pid" 2>/dev/null || true
node_pid=""

# Tron compile leg last, leaving the Tron artifact as the
# run's final state.
rm -rf build
npx tronbox compile
[[ -f build/contracts/EvmHeadSpecimen.json ]]
echo "TronBox artifact SHA-256: $(sha256sum build/contracts/EvmHeadSpecimen.json | cut -d' ' -f1)"
echo "Executed grade: compile-verified under TronBox (tron-solc 0.8.24); unit-tested via TronBox's EVM test mode against a local anvil instance. Not executed on TVM; not deployed to any Tron network."
