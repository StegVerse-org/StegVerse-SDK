#!/bin/sh
# Failure specimen F-37 (the check that has never refused):
# run the experiment suite. The suite proves the intact record
# passes both verifiers; the truncated and genesis-dropped
# records pass the links-only verifier (the historical R3-02
# failure, reproduced) and are refused by the ends verifier
# for the named reasons; and the altered text is refused by
# both, at the broken link.
set -eu
cd "demo-library/failure-untested-check" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_verifier -v
