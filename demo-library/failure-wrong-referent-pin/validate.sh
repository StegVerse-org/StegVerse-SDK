#!/bin/sh
# Failure specimen F-32 (the pin that binds the wrong
# object): run the experiment suite. The suite reproduces
# the historical failure (the harness chain's terminal
# pinned under the named chain's label), proves the form
# check passes on the defective pin exactly as on a sound
# one, and proves recomputation of the named chain's own
# genesis refuses the weld, naming both hashes.
set -eu
cd "demo-library/failure-wrong-referent-pin" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_weld -v
