#!/usr/bin/env bash
set -euo pipefail

cd demo-library/evm-anchor-specimen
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

foundry_version="v1.3.1"
curl -fsSL --retry 3 "https://github.com/foundry-rs/foundry/releases/download/${foundry_version}/foundry_${foundry_version}_linux_amd64.tar.gz" -o "$tmp/foundry.tar.gz"
echo "baad3e1b06d6f310d210c93e95258a03d923fe610f8d0742138f2245f94abd7c  $tmp/foundry.tar.gz" | sha256sum -c -
tar -xzf "$tmp/foundry.tar.gz" -C "$tmp"
curl -fsSL --retry 3 "https://github.com/ethereum/solidity/releases/download/v0.8.24/solc-static-linux" -o "$tmp/solc"
echo "fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f  $tmp/solc" | sha256sum -c -
chmod +x "$tmp/solc"
export PATH="$tmp:$PATH"
export FOUNDRY_SOLC="$tmp/solc"
forge --version
forge clean
forge build
first_hash="$(cast keccak "$(forge inspect EvmHeadSpecimen deployedBytecode)")"
forge clean
forge build
second_hash="$(cast keccak "$(forge inspect EvmHeadSpecimen deployedBytecode)")"
[[ "$first_hash" == "$second_hash" ]]
echo "Reproducible deployed bytecode hash: $first_hash (both clean builds)"

creation="$(forge inspect EvmHeadSpecimen bytecode)"
genesis="$(cast abi-encode 'constructor(uint256,bytes32,bytes32,bytes32,uint256,uint256)' 7 0x000000000000000000000000000000000000000000000000000000000000002a 0x31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab 0x161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc 5 100)"
expected_hash=""
rpc="http://127.0.0.1:18545"
for chain_id in 1 8453 137 42161 56; do
  echo "=== Local chain ID $chain_id ==="
  anvil --silent --host 127.0.0.1 --port 18545 --chain-id "$chain_id" > /dev/null 2>&1 &
  node_pid=$!
  ready=false
  for _ in {1..100}; do
    kill -0 "$node_pid"
    if [[ "$(cast chain-id --rpc-url "$rpc" 2>/dev/null || true)" == "$chain_id" ]]; then
      ready=true
      break
    fi
    sleep 0.1
  done
  [[ "$ready" == true ]]
  account="$(cast rpc --rpc-url "$rpc" eth_accounts | jq -er '.[0]')"
  receipt="$(cast send --rpc-url "$rpc" --unlocked --from "$account" --create "${creation}${genesis#0x}" --json)"
  address="$(jq -er '.contractAddress | select(. != null)' <<< "$receipt")"
  code="$(cast code --rpc-url "$rpc" "$address")"
  [[ "$code" != "0x" ]]
  hash="$(cast keccak "$code")"
  echo "Chain ID $chain_id deployed bytecode hash: $hash"
  [[ "$hash" == "$first_hash" ]]
  if [[ -n "$expected_hash" ]]; then
    [[ "$hash" == "$expected_hash" ]]
  fi
  expected_hash="$hash"
  EXPECTED_CHAIN_ID="$chain_id" forge test --fork-url "$rpc" -vv
  kill "$node_pid"
  wait "$node_pid" || true
  node_pid=""
done
echo "All five local chain configurations passed with identical deployed bytecode."
