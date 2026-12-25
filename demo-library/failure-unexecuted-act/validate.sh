#!/bin/sh
# Failure specimen F-35 (the act recorded but not executed):
# run the experiment suite. The suite proves the record claims
# the refund and replays clean while the world has not moved,
# that the divergence check at the external referent flags the
# unexecuted refund naming its amount, and that execution in
# the world - and only execution - clears the divergence and
# lets the confirmed head agree with the record's head.
set -eu
cd "demo-library/failure-unexecuted-act" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_refund -v
