set -eu
grep -q "replays to MATCH" /tmp/skap-vault-demo.log
grep -q "DEMO PASS" /tmp/skap-vault-demo.log
echo "SKAP_VAULT_DEMO_VERDICT_ON_RECORD"
