#!/bin/sh
# Failure specimen F-28 (the probe admitted): run the
# experiment suite. The suite reproduces the historical
# admission under the unvalidated door, proves the reader-side
# census flags exactly the self-condemning entries, and proves
# the fail-closed door refuses the null digest and malformed
# digests with the refusals receipted.
set -eu
cd "demo-library/failure-probe-admitted" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_anchor_writer -v
