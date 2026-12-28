#!/bin/sh
# Failure specimen F-01 (silent truncation at the write): run
# the experiment suite. The suite reproduces the cut under the
# truncating writer and shows replay does not see it, proves
# the twin comparison finds the cut and its lost text exactly,
# proves the record alone yields indications and no verdict,
# and proves the remediation restores what a twin holds and
# names what it cannot speak for.
set -eu
cd "demo-library/failure-silent-truncation" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_label_writer -v
