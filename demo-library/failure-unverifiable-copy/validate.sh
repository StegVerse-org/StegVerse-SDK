#!/bin/sh
# Failure specimen F-36 (the copy that cannot carry the check):
# run the experiment suite. The suite proves the incomplete
# bundle is refused with exactly the missing inputs named and
# no verdict issued, that the verifier never falls back to the
# working directory, that the complete bundle reaches its
# verdict from its own files alone, and that tampering with
# one bundled export changes the verdict.
set -eu
cd "demo-library/failure-unverifiable-copy" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_bundle -v
