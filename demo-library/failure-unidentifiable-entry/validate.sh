#!/bin/sh
# Failure specimen F-30 (the entry a stranger cannot
# identify): run the experiment suite. The suite proves the
# below-standard entries fail the stranger test on all three
# questions while their digests verify, proves the additive
# cure entries bring the folded read to the standard, and
# proves the originals' bytes are unchanged by the cure.
set -eu
cd "demo-library/failure-unidentifiable-entry" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_entries -v
