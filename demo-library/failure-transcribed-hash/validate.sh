#!/bin/sh
# Failure specimen F-03 (transcription inside a signed
# statement): run the experiment suite. The suite reproduces
# the 63-character hash from a split literal and shows the
# statement signs and verifies while departing from the
# record, proves the form check names the malformed field
# without knowing the right value, proves only derivation
# catches a wrong value of the right length, and proves the
# remediation refuses to sign a malformed statement.
set -eu
cd "demo-library/failure-transcribed-hash" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_statement_builder -v
